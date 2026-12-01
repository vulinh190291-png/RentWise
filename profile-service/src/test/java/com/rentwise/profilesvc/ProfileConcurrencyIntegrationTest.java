package com.rentwise.profilesvc;

import org.junit.jupiter.api.*;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

@SpringBootTest(properties={"spring.cloud.nacos.discovery.enabled=false", "spring.jpa.hibernate.ddl-auto=validate", "rentwise.internal-key=backend03-isolated-test-only-key"})
@EnabledIfEnvironmentVariable(named="BACKEND03_PROFILE_DB_URL", matches=".+")
class ProfileConcurrencyIntegrationTest {
    @Autowired ProfileSnapshotService service;
    @Autowired JdbcTemplate jdbc;
    @jakarta.persistence.PersistenceContext jakarta.persistence.EntityManager entityManager;
    @MockitoSpyBean ProfileSyncCheckpointRepository checkpoints;
    static final AtomicLong IDS=new AtomicLong(System.currentTimeMillis());
    @DynamicPropertySource static void db(DynamicPropertyRegistry p) {
        String url=System.getenv("BACKEND03_PROFILE_DB_URL");
        if (url==null || !url.matches("jdbc:mysql://127\\.0\\.0\\.1:3306/rentwise_backend03_[a-z0-9_]+(?:\\?.*)?")) throw new IllegalArgumentException("Isolated MySQL only");
        p.add("spring.datasource.url",()->url);
        p.add("spring.datasource.username",()->System.getenv().getOrDefault("DB_USERNAME","root"));
        p.add("spring.datasource.password",()->System.getenv("DB_PASSWORD"));
    }
    static ProfileSnapshot snapshot(long version,boolean correct) {
        var topics=List.of("DEPOSIT_RETURN","EARLY_TERMINATION","REPAIR_RESPONSIBILITY","COST_BEARING","BREACH_LIABILITY");
        var facts=topics.stream().map(t->new ProfileSnapshot.AnswerFact(t,"EASY",correct)).toList();
        return new ProfileSnapshot(version,facts.stream().map(f->new ProfileSnapshot.TopicFacts(f.topic(),List.of(f))).toList(),facts);
    }
    List<Object> race(long user,long version) throws Exception {
        // Pin the original read-before-write race; fixed locking path does not use this unlocked read.
        var reads=new CyclicBarrier(2);
        doAnswer(inv->{var row=Optional.ofNullable(entityManager.find(ProfileSyncCheckpoint.class,user));reads.await(5,TimeUnit.SECONDS);return row;}).when(checkpoints).findById(user);
        var start=new CountDownLatch(1);var pool=Executors.newFixedThreadPool(2);
        try {
            List<Future<Object>> futures=new ArrayList<>();
            for(int i=0;i<2;i++) futures.add(pool.submit(()->{start.await();try{return service.sync(user,snapshot(version,true));}catch(Exception ex){return ex;}}));
            start.countDown();var result=new ArrayList<Object>();for(var f:futures)result.add(f.get(15,TimeUnit.SECONDS));return result;
        } finally {pool.shutdownNow();reset(checkpoints);}
    }
    @Test void sameVersionConcurrentSyncDoesNotFailOrRewrite() throws Exception {
        long user=IDS.incrementAndGet();service.sync(user,snapshot(1,false));
        var results=race(user,2);
        assertThat(results).allMatch(ProfileSnapshotService.ProfileView.class::isInstance);
        assertThat(jdbc.queryForObject("select last_answer_id from profile_sync_checkpoint where user_id=?",Long.class,user)).isEqualTo(2);
        assertThat(jdbc.queryForObject("select count(*) from user_mastery where user_id=?",Long.class,user)).isEqualTo(5);
    }
    @Test void concurrentFirstCheckpointCreationDoesNotFail() throws Exception {
        long user=IDS.incrementAndGet();var results=race(user,1);
        assertThat(results).allMatch(ProfileSnapshotService.ProfileView.class::isInstance);
        assertThat(jdbc.queryForObject("select count(*) from user_mastery where user_id=?",Long.class,user)).isEqualTo(5);
    }
    @Test void olderSnapshotCannotOverwriteNewerAndSameVersionIsNoOp() {
        long user=IDS.incrementAndGet();var latest=service.sync(user,snapshot(8,true));
        var before=jdbc.queryForList("select * from user_mastery where user_id=? order by topic",user);
        assertThat(service.sync(user,snapshot(7,false))).isEqualTo(latest);
        assertThat(service.sync(user,snapshot(8,false))).isEqualTo(latest);
        assertThat(jdbc.queryForList("select * from user_mastery where user_id=? order by topic",user)).isEqualTo(before);
    }
}

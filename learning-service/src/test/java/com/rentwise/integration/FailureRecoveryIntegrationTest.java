package com.rentwise.integration;

import com.rentwise.common.exception.*;
import com.rentwise.profile.sync.*;
import com.rentwise.training.service.*;
import com.rentwise.training.dto.*;
import com.rentwise.plan.repository.TrainingPlanRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.net.ServerSocket;
import java.io.*;
import java.nio.charset.StandardCharsets;
import org.junit.jupiter.api.*;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.*;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.transaction.PlatformTransactionManager;
import java.net.InetSocketAddress;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static org.assertj.core.api.Assertions.*;

@SpringBootTest(properties={"rentwise.profile.remote-enabled=true","rentwise.profile.worker-enabled=false","spring.cloud.nacos.discovery.enabled=false"})
@ActiveProfiles("test")
@EnabledIfEnvironmentVariable(named="BACKEND03_LEARNING_DB_URL",matches=".+")
@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
class FailureRecoveryIntegrationTest {
    @Autowired ProfileSyncLeaseStore leases;
    @Autowired ProfileSyncJobRepository jobs;
    @Autowired LearningRecoveryService recovery;
    @Autowired TrainingFacade training;
    @Autowired DiagnosisWorkflowService diagnosis;
    @Autowired DiagnosisPersistenceService diagnosisPersistence;
    @Autowired AssessmentWorkflowService assessment;
    @Autowired TrainingWorkflowService trainingWorkflow;
    @Autowired TrainingPlanRepository plans;
    @Autowired PlatformTransactionManager tx;
    @Autowired JdbcTemplate jdbc;
    @org.springframework.test.context.bean.override.mockito.MockitoSpyBean com.rentwise.plan.service.PlanService planService;
    static final AtomicLong IDS=new AtomicLong(System.currentTimeMillis());
    static final AtomicReference<String> MODE=new AtomicReference<>("UP");
    static final Map<Long,Map<String,Object>> PROFILES=new ConcurrentHashMap<>();
    static final Map<Long,AtomicInteger> SYNC_CALLS=new ConcurrentHashMap<>();
    static final ObjectMapper JSON=new ObjectMapper();
    static ServerSocket server;
    static ExecutorService serverThreads;
    @DynamicPropertySource static void properties(DynamicPropertyRegistry p) throws Exception {
        String url=System.getenv("BACKEND03_LEARNING_DB_URL");
        if(url==null || !url.matches("jdbc:mysql://127\\.0\\.0\\.1:3306/rentwise_backend03_[a-z0-9_]+(?:\\?.*)?"))throw new IllegalArgumentException("Isolated Backend03 MySQL only");
        server=new ServerSocket();server.bind(new InetSocketAddress("127.0.0.1",0));
        serverThreads=Executors.newCachedThreadPool();
        serverThreads.submit(()->{while(!server.isClosed()) {
            try {var socket=server.accept();serverThreads.submit(()->{
                try(socket) {
                    var reader=new BufferedReader(new InputStreamReader(socket.getInputStream(),StandardCharsets.UTF_8));
                    String request=reader.readLine();int length=0;boolean chunked=false;String line;
                    while((line=reader.readLine())!=null && !line.isEmpty()) {
                        if(line.toLowerCase().startsWith("content-length:"))length=Integer.parseInt(line.substring(15).trim());
                        if(line.toLowerCase().contains("transfer-encoding: chunked"))chunked=true;
                    }
                    var payload=new StringBuilder();
                    do {
                        int size=chunked?Integer.parseInt(reader.readLine().split(";",2)[0].trim(),16):length;
                        if(chunked && size==0){reader.readLine();break;}
                        char[] block=new char[size];int offset=0;while(offset<size){int n=reader.read(block,offset,size-offset);if(n<0)throw new EOFException();offset+=n;}
                        payload.append(block);if(chunked)reader.readLine();
                    }while(chunked);
                    if(MODE.get().equals("DISCONNECTED")){socket.setSoLinger(true,0);return;}
                    if(MODE.get().equals("SLOW"))Thread.sleep(400);
                    int status=200;Map<String,Object> body=null;
                    if(MODE.get().equals("DOWN")) status=500;
                    else {
                        String[] parts=request.split(" ");long user=Long.parseLong(parts[1].split("/")[3]);
                        if(parts[0].equals("POST")) {
                            SYNC_CALLS.computeIfAbsent(user,k->new AtomicInteger()).incrementAndGet();
                            var snapshot=JSON.readTree(payload.toString());var topics=new ArrayList<Map<String,Object>>();
                            for(var topic:snapshot.get("topics"))topics.add(Map.of("topic",topic.get("topic").asText(),"topicName","fixture","masteryScore",40,"level","WEAK","consecutiveWrong",0,"lastDifficulty","EASY"));
                            PROFILES.put(user,Map.of("userId",user,"topics",topics,"snapshotVersion",snapshot.get("snapshotVersion").asLong()));
                        }
                        body=PROFILES.get(user);if(body==null)status=404;
                    }
                    byte[] bytes=body==null?new byte[0]:JSON.writeValueAsBytes(body);
                    var output=socket.getOutputStream();
                    output.write(("HTTP/1.1 "+status+" Fixture\r\nContent-Type: application/json\r\nContent-Length: "+bytes.length+"\r\nConnection: close\r\n\r\n").getBytes(StandardCharsets.UTF_8));output.write(bytes);output.flush();
                } catch(Exception ignored){ /* expected injected disconnect/timeout */ }
            });}catch(IOException ex){if(!server.isClosed())throw new RuntimeException(ex);}
        }});
        p.add("spring.datasource.url",()->url);p.add("spring.datasource.driver-class-name",()->"com.mysql.cj.jdbc.Driver");
        p.add("spring.datasource.username",()->System.getenv().getOrDefault("DB_USERNAME","root"));p.add("spring.datasource.password",()->System.getenv("DB_PASSWORD"));
        p.add("spring.jpa.hibernate.ddl-auto",()->"validate");
        p.add("rentwise.profile.base-url",()->"http://127.0.0.1:"+server.getLocalPort());
        p.add("rentwise.profile.mode",()->"fixed");p.add("rentwise.profile.read-timeout-ms",()->150);
    }
    @AfterAll static void stopFixture() throws Exception {if(server!=null)server.close();if(serverThreads!=null)serverThreads.shutdownNow();}
    @BeforeEach void up(){MODE.set("UP");}
    long job(long user){return jobs.saveAndFlush(new ProfileSyncJob(user)).getId();}
    String status(long id){return jdbc.queryForObject("select status from profile_sync_outbox where id=?",String.class,id);}
    void expire(long id){jdbc.update("update profile_sync_outbox set lease_until=TIMESTAMPADD(SECOND,-1,CURRENT_TIMESTAMP(6)) where id=?",id);}
    List<Optional<ProfileSyncLeaseStore.Claim>> compete() throws Exception {
        var start=new CountDownLatch(1);var pool=Executors.newFixedThreadPool(2);
        try {var a=pool.submit(()->{start.await();return leases.claim();});var b=pool.submit(()->{start.await();return leases.claim();});start.countDown();return List.of(a.get(5,TimeUnit.SECONDS),b.get(5,TimeUnit.SECONDS));}finally{pool.shutdownNow();}
    }
    DiagnosisStartResponse answered(long user){var s=training.startDiagnosis(user);s.cases().forEach(c->training.submitDiagnosisAnswer(user,s.sessionId(),c.caseId(),true));return s;}
    long count(String table,long user){return jdbc.queryForObject("select count(*) from "+table+" where user_id=?",Long.class,user);}
    void runWorker(){new ProfileSyncRetryWorker(leases,recovery,true).retryPending();}

    @Test @Order(1) void twoDatabaseWorkersClaimOnlyOnce() throws Exception {
        long id=job(IDS.incrementAndGet());var claims=compete().stream().flatMap(Optional::stream).toList();
        assertThat(claims).hasSize(1);assertThat(claims.get(0).id()).isEqualTo(id);assertThat(leases.complete(claims.get(0))).isTrue();
    }
    @Test @Order(2) void expiredOwnerCannotOverwriteReplacementOrExtendExpiredClaim() {
        long id=job(IDS.incrementAndGet());var old=leases.claim().orElseThrow();expire(id);
        assertThat(leases.complete(old)).isFalse();var current=leases.claim().orElseThrow();
        assertThat(current.token()).isNotEqualTo(old.token());assertThat(current.attempt()).isEqualTo(2);
        assertThat(leases.fail(old,new IllegalStateException("secret must never persist"))).isFalse();
        assertThat(leases.complete(old)).isFalse();assertThat(leases.complete(current)).isTrue();
        assertThat(status(id)).isEqualTo("DONE");
    }
    @Test @Order(3) void retriesAreBoundedBackedOffAndFinalCrashIsRetained() {
        long id=job(IDS.incrementAndGet());
        for(int i=1;i<=5;i++) {
            var claim=leases.claim().orElseThrow();assertThat(claim.attempt()).isEqualTo(i);
            assertThat(leases.fail(claim,new IllegalStateException("password=not-for-logs"))).isTrue();
            assertThat(jdbc.queryForObject("select last_error from profile_sync_outbox where id=?",String.class,id)).isEqualTo("IllegalStateException");
            assertThat(leases.claim()).isEmpty();
            if(i<5)jdbc.update("update profile_sync_outbox set next_attempt_at=CURRENT_TIMESTAMP(6) where id=?",id);
        }
        assertThat(status(id)).isEqualTo("FAILED");
        long crashed=job(IDS.incrementAndGet());jdbc.update("update profile_sync_outbox set attempts=4 where id=?",crashed);
        var last=leases.claim().orElseThrow();expire(crashed);assertThat(leases.claim()).isEmpty();
        assertThat(status(crashed)).isEqualTo("FAILED");assertThat(leases.complete(last)).isFalse();
    }
    @Test @Order(4) void diagnosisLocalCommitSurvivesRemoteFailureAndWorkerRestoresProfileAndPlan() {
        long user=IDS.incrementAndGet();var s=answered(user);MODE.set("DOWN");
        assertThatThrownBy(()->diagnosis.finish(user,s.sessionId())).isInstanceOf(CommittedSyncException.class);
        assertThat(count("answer_record",user)).isEqualTo(10);assertThat(count("profile_sync_outbox",user)).isEqualTo(1);assertThat(count("training_plan",user)).isZero();
        MODE.set("UP");runWorker();assertThat(count("training_plan",user)).isEqualTo(1);
        assertThat(jdbc.queryForObject("select profile_revision from training_plan where user_id=?",Long.class,user)).isEqualTo(10);
        assertThat(diagnosis.finish(user,s.sessionId()).syncStatus()).isEqualTo("SYNCED");assertThat(count("profile_sync_outbox",user)).isEqualTo(1);
    }
    @Test @Order(5) void assessmentSlowResponseIsPendingThenSamePayloadRecoversWithoutNewFacts() {
        long user=IDS.incrementAndGet();var d=answered(user);diagnosis.finish(user,d.sessionId());runWorker();
        var s=assessment.start(user);var payload=new AssessmentFinishRequest(s.cases().stream().map(c->new AssessmentAnswerInput(c.caseId(),true)).toList());
        MODE.set("SLOW");
        assertThatThrownBy(()->assessment.finish(user,s.sessionId(),payload)).isInstanceOfSatisfying(CommittedSyncException.class,e->assertThat(e.status().value()).isEqualTo(504));
        assertThat(count("answer_record",user)).isEqualTo(15);MODE.set("UP");
        assertThat(assessment.finish(user,s.sessionId(),payload).syncStatus()).isEqualTo("SYNCED");runWorker();
        assertThat(count("answer_record",user)).isEqualTo(15);assertThat(count("profile_sync_outbox",user)).isEqualTo(2);
    }
    @Test @Order(6) void trainingRequestIdAndPendingFeedbackRemainCompatible() {
        long user=IDS.incrementAndGet();var d=answered(user);diagnosis.finish(user,d.sessionId());runWorker();
        MODE.set("DOWN");var request=UUID.randomUUID();long caseId=d.cases().get(0).caseId();
        var pending=trainingWorkflow.submit(user,caseId,true,request);assertThat(pending.syncStatus()).isEqualTo("PENDING");assertThat(pending.feedback()).isNotNull();
        MODE.set("UP");runWorker();var replay=trainingWorkflow.submit(user,caseId,true,request);
        assertThat(replay.syncStatus()).isEqualTo("SYNCED");assertThat(replay.answer()).isEqualTo(pending.answer());assertThat(count("answer_record",user)).isEqualTo(11);
    }
    @Test @Order(7) void recommendationCannotRegressAndConcurrentCreationIsUnique() throws Exception {
        long user=IDS.incrementAndGet();var template=new TransactionTemplate(tx);
        template.executeWithoutResult(s->plans.upsertCurrent(user,"DEPOSIT_RETURN","HARD",20));
        template.executeWithoutResult(s->plans.upsertCurrent(user,"COST_BEARING","EASY",19));
        assertThat(jdbc.queryForObject("select profile_revision from training_plan where user_id=?",Long.class,user)).isEqualTo(20);
        assertThat(jdbc.queryForObject("select focus_topic from training_plan where user_id=?",String.class,user)).isEqualTo("DEPOSIT_RETURN");
        long fresh=IDS.incrementAndGet();var pool=Executors.newFixedThreadPool(2);
        try {var a=pool.submit(()->template.executeWithoutResult(s->plans.upsertCurrent(fresh,"DEPOSIT_RETURN","EASY",1)));var b=pool.submit(()->template.executeWithoutResult(s->plans.upsertCurrent(fresh,"COST_BEARING","HARD",2)));a.get(5,TimeUnit.SECONDS);b.get(5,TimeUnit.SECONDS);}finally{pool.shutdownNow();}
        assertThat(count("training_plan",fresh)).isEqualTo(1);assertThat(jdbc.queryForObject("select profile_revision from training_plan where user_id=?",Long.class,fresh)).isEqualTo(2);
    }

    @Test @Order(8) void failedTaskManualRequeueIsIdempotentAndPreservesOriginal() {
        long user=IDS.incrementAndGet();long id=job(user);
        jdbc.update("update profile_sync_outbox set status='FAILED',attempts=5,last_error='HTTP_502' where id=?",id);
        var template=new TransactionTemplate(tx);
        for(int i=0;i<2;i++)template.executeWithoutResult(s->{
            jdbc.queryForList("select id from profile_sync_outbox where id=? for update",id);
            jdbc.update("insert into profile_sync_outbox(user_id,status,attempts,next_attempt_at,created_at) select user_id,'PENDING',0,CURRENT_TIMESTAMP(6),CURRENT_TIMESTAMP(6) from profile_sync_outbox where id=? and status='FAILED'",id);
            jdbc.update("update profile_sync_outbox set status='REQUEUED' where id=? and status='FAILED'",id);
        });
        assertThat(count("profile_sync_outbox",user)).isEqualTo(2);assertThat(status(id)).isEqualTo("REQUEUED");
        assertThat(jdbc.queryForObject("select attempts from profile_sync_outbox where id=?",Integer.class,id)).isEqualTo(5);
        assertThat(jdbc.queryForObject("select last_error from profile_sync_outbox where id=?",String.class,id)).isEqualTo("HTTP_502");
        assertThat(leases.complete(leases.claim().orElseThrow())).isTrue();
    }

    @Test @Order(9) void profileSuccessButPlanFailureCannotMarkRecoveryDone() {
        long user=IDS.incrementAndGet();var s=answered(user);MODE.set("DOWN");
        assertThatThrownBy(()->diagnosis.finish(user,s.sessionId())).isInstanceOf(CommittedSyncException.class);
        MODE.set("UP");org.mockito.Mockito.doThrow(new IllegalStateException("fixture plan unavailable")).when(planService).initializePlan(user);
        try {runWorker();} finally {org.mockito.Mockito.reset(planService);}
        long id=jdbc.queryForObject("select id from profile_sync_outbox where user_id=?",Long.class,user);
        assertThat(status(id)).isEqualTo("PENDING");assertThat(PROFILES).containsKey(user);assertThat(count("training_plan",user)).isZero();
        jdbc.update("update profile_sync_outbox set next_attempt_at=CURRENT_TIMESTAMP(6) where id=?",id);runWorker();
        assertThat(status(id)).isEqualTo("DONE");assertThat(count("training_plan",user)).isEqualTo(1);
    }

    @Test @Order(10) void twoWorkersDeliverOneJobAndRestoreOnePlan() throws Exception {
        long user=IDS.incrementAndGet();var s=answered(user);diagnosisPersistence.finishAndEnqueue(user,s.sessionId());
        var start=new CountDownLatch(1);var pool=Executors.newFixedThreadPool(2);
        try {var a=pool.submit(()->{start.await();runWorker();return true;});var b=pool.submit(()->{start.await();runWorker();return true;});start.countDown();a.get(10,TimeUnit.SECONDS);b.get(10,TimeUnit.SECONDS);}finally{pool.shutdownNow();}
        assertThat(SYNC_CALLS.get(user).get()).isEqualTo(1);assertThat(count("training_plan",user)).isEqualTo(1);
        assertThat(jdbc.queryForObject("select status from profile_sync_outbox where user_id=?",String.class,user)).isEqualTo("DONE");
    }

    @Test @Order(11) void childJvmCrashAndFreshJvmRecoverExpiredCommittedLease() throws Exception {
        long id=job(IDS.incrementAndGet());
        var javaCommand=java.nio.file.Path.of(System.getProperty("java.home"),"bin","java.exe").toString();
        var cp=System.getProperty("surefire.test.class.path",System.getProperty("java.class.path"));
        var crash=new ProcessBuilder(javaCommand,"-cp",cp,RecoveryProcessProbe.class.getName(),"crash").redirectErrorStream(true).start();
        assertThat(crash.waitFor(15,TimeUnit.SECONDS)).isTrue();assertThat(crash.exitValue()).isEqualTo(23);
        assertThat(status(id)).isEqualTo("PROCESSING");Thread.sleep(1100);
        var restart=new ProcessBuilder(javaCommand,"-cp",cp,RecoveryProcessProbe.class.getName(),"complete").redirectErrorStream(true).start();
        assertThat(restart.waitFor(15,TimeUnit.SECONDS)).isTrue();assertThat(restart.exitValue()).isZero();
        assertThat(status(id)).isEqualTo("DONE");assertThat(jdbc.queryForObject("select attempts from profile_sync_outbox where id=?",Integer.class,id)).isEqualTo(2);
    }

    @Test @Order(12) void transportDisconnectPreservesFactsAndRecoveryRestoresPlan() {
        long user=IDS.incrementAndGet();var session=answered(user);MODE.set("DISCONNECTED");
        assertThatThrownBy(()->diagnosis.finish(user,session.sessionId()))
            .isInstanceOfSatisfying(CommittedSyncException.class,e->assertThat(e.status().value()).isEqualTo(502));
        assertThat(count("answer_record",user)).isEqualTo(10);
        assertThat(count("training_plan",user)).isZero();
        MODE.set("UP");runWorker();
        assertThat(count("answer_record",user)).isEqualTo(10);
        assertThat(count("training_plan",user)).isEqualTo(1);
        assertThat(jdbc.queryForObject("select status from profile_sync_outbox where user_id=?",String.class,user)).isEqualTo("DONE");
    }
}

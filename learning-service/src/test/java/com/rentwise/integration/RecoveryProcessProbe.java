package com.rentwise.integration;

import com.rentwise.profile.sync.ProfileSyncLeaseStore;
import org.springframework.context.annotation.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.annotation.EnableTransactionManagement;
import javax.sql.DataSource;

/** Child JVM probe: only an isolated DB, no application server or existing process is touched. */
public class RecoveryProcessProbe {
    @org.springframework.boot.test.context.TestConfiguration @EnableTransactionManagement
    static class Config {
        @Bean DataSource dataSource() {
            String url=System.getenv("BACKEND03_LEARNING_DB_URL");
            if(url==null || !url.matches("jdbc:mysql://127\\.0\\.0\\.1:3306/rentwise_backend03_[a-z0-9_]+(?:\\?.*)?"))throw new IllegalArgumentException("Isolated database required");
            return new DriverManagerDataSource(url,System.getenv().getOrDefault("DB_USERNAME","root"),System.getenv("DB_PASSWORD"));
        }
        @Bean JdbcTemplate jdbc(DataSource d){return new JdbcTemplate(d);}
        @Bean PlatformTransactionManager tx(DataSource d){return new DataSourceTransactionManager(d);}
        @Bean ProfileSyncLeaseStore leases(JdbcTemplate jdbc){return new ProfileSyncLeaseStore(jdbc,1,5,1,5);}
    }
    public static void main(String[] args) {
        try(var context=new AnnotationConfigApplicationContext(Config.class)) {
            var store=context.getBean(ProfileSyncLeaseStore.class);var c=store.claim().orElseThrow();
            System.out.println("CLAIM id="+c.id()+" attempt="+c.attempt());System.out.flush();
            if(args[0].equals("crash"))Runtime.getRuntime().halt(23);
            if(!store.complete(c))throw new IllegalStateException("Lease lost before probe completion");
        }
    }
}

package com.rentwise.profile.sync;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.*;
import java.util.*;

/** Short MySQL transactions only. Remote calls happen after the claim commits. */
@Service
public class ProfileSyncLeaseStore {
    private final JdbcTemplate jdbc;
    private final int leaseSeconds, maxAttempts, baseDelaySeconds, maxDelaySeconds;
    public ProfileSyncLeaseStore(JdbcTemplate jdbc,
            @Value("${rentwise.profile.lease-seconds:30}") int leaseSeconds,
            @Value("${rentwise.profile.max-attempts:5}") int maxAttempts,
            @Value("${rentwise.profile.retry-base-seconds:5}") int baseDelaySeconds,
            @Value("${rentwise.profile.retry-max-seconds:300}") int maxDelaySeconds) {
        if(leaseSeconds<1 || leaseSeconds>3600 || maxAttempts<1 || maxAttempts>20 || baseDelaySeconds<1 || maxDelaySeconds<baseDelaySeconds || maxDelaySeconds>86400)
            throw new IllegalArgumentException("Invalid recovery limits");
        this.jdbc=jdbc;this.leaseSeconds=leaseSeconds;this.maxAttempts=maxAttempts;
        this.baseDelaySeconds=baseDelaySeconds;this.maxDelaySeconds=maxDelaySeconds;
    }
    public record Claim(long id,long userId,String token,int attempt) {}

    @Transactional(propagation=Propagation.REQUIRES_NEW)
    public Optional<Claim> claim() {
        jdbc.update("""
            UPDATE profile_sync_outbox SET status='FAILED',lease_token=NULL,lease_until=NULL,
              last_error='ATTEMPTS_EXHAUSTED',finished_at=CURRENT_TIMESTAMP(6)
            WHERE attempts>=? AND ((status='PROCESSING' AND lease_until<=CURRENT_TIMESTAMP(6))
              OR (status='PENDING' AND next_attempt_at<=CURRENT_TIMESTAMP(6)))
            """,maxAttempts);
        var rows=jdbc.query("""
            SELECT id,user_id,attempts FROM profile_sync_outbox
            WHERE attempts<? AND ((status='PENDING' AND next_attempt_at<=CURRENT_TIMESTAMP(6))
              OR (status='PROCESSING' AND lease_until<=CURRENT_TIMESTAMP(6)))
            ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED
            """,(rs,n)->new Claim(rs.getLong(1),rs.getLong(2),UUID.randomUUID().toString(),rs.getInt(3)+1),maxAttempts);
        if(rows.isEmpty())return Optional.empty();
        var c=rows.get(0);
        jdbc.update("""
            UPDATE profile_sync_outbox SET status='PROCESSING',attempts=?,lease_token=?,
              lease_until=TIMESTAMPADD(SECOND,?,CURRENT_TIMESTAMP(6)),finished_at=NULL WHERE id=?
            """,c.attempt(),c.token(),leaseSeconds,c.id());
        return Optional.of(c);
    }
    @Transactional(propagation=Propagation.REQUIRES_NEW)
    public boolean complete(Claim c) {
        return jdbc.update("""
            UPDATE profile_sync_outbox SET status='DONE',finished_at=CURRENT_TIMESTAMP(6),last_error=NULL,
              lease_token=NULL,lease_until=NULL
            WHERE id=? AND status='PROCESSING' AND lease_token=? AND lease_until>CURRENT_TIMESTAMP(6)
            """,c.id(),c.token())==1;
    }
    @Transactional(propagation=Propagation.REQUIRES_NEW)
    public boolean fail(Claim c,Exception failure) {
        long delay=Math.min(maxDelaySeconds,(long)baseDelaySeconds*(1L<<Math.min(c.attempt()-1,20)));
        String code=failure instanceof com.rentwise.common.exception.DomainException domain
                ? "HTTP_"+domain.status().value() : failure.getClass().getSimpleName();
        code=code.replaceAll("[^A-Za-z0-9_]", "");
        if(code.length()>64)code=code.substring(0,64);
        return jdbc.update("""
            UPDATE profile_sync_outbox SET status=?,last_error=?,
              next_attempt_at=TIMESTAMPADD(SECOND,?,CURRENT_TIMESTAMP(6)),
              finished_at=CASE WHEN attempts>=? THEN CURRENT_TIMESTAMP(6) ELSE NULL END,
              lease_token=NULL,lease_until=NULL
            WHERE id=? AND status='PROCESSING' AND lease_token=? AND lease_until>CURRENT_TIMESTAMP(6)
            """,c.attempt()>=maxAttempts?"FAILED":"PENDING",code,delay,maxAttempts,c.id(),c.token())==1;
    }
}

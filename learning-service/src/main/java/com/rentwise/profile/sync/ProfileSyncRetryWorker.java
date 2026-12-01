package com.rentwise.profile.sync;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
@ConditionalOnProperty(prefix="rentwise.profile",name="remote-enabled",havingValue="true")
public class ProfileSyncRetryWorker {
    private static final Logger log=LoggerFactory.getLogger(ProfileSyncRetryWorker.class);
    private final ProfileSyncLeaseStore leases;
    private final LearningRecoveryService recovery;
    private final boolean enabled;
    public ProfileSyncRetryWorker(ProfileSyncLeaseStore leases,LearningRecoveryService recovery,
            @Value("${rentwise.profile.worker-enabled:true}") boolean enabled) {
        this.leases=leases;this.recovery=recovery;this.enabled=enabled;
    }
    @Scheduled(fixedDelayString="${rentwise.profile.retry-delay-ms:10000}",initialDelayString="${rentwise.profile.retry-initial-ms:10000}")
    public void retryPending() {
        if(!enabled)return;
        for(int i=0;i<20;i++) {
            var next=leases.claim();if(next.isEmpty())return;
            var claim=next.get();
            try {
                recovery.recover(claim.userId());
                boolean applied=leases.complete(claim);
                log.info("Learning recovery jobId={} attempt={} completed={} (false means lease lost)",claim.id(),claim.attempt(),applied);
            } catch(Exception ex) {
                boolean applied=leases.fail(claim,ex);
                log.warn("Learning recovery jobId={} attempt={} failureType={} stateUpdated={}",claim.id(),claim.attempt(),ex.getClass().getSimpleName(),applied);
            }
        }
    }
}

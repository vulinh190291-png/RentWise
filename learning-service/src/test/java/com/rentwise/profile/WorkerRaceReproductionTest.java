package com.rentwise.profile;
import com.rentwise.profile.sync.*;
import org.junit.jupiter.api.Test;
import java.util.Optional;
import static org.mockito.Mockito.*;
class WorkerRaceReproductionTest {
    @Test void workerOnlyExecutesJobsWithCommittedClaim() {
        var leases=mock(ProfileSyncLeaseStore.class);var recovery=mock(LearningRecoveryService.class);
        var c=new ProfileSyncLeaseStore.Claim(1,9,"test-token",1);
        when(leases.claim()).thenReturn(Optional.of(c),Optional.empty());
        when(leases.complete(c)).thenReturn(true);
        new ProfileSyncRetryWorker(leases,recovery,true).retryPending();
        var order=inOrder(leases,recovery);order.verify(leases).claim();order.verify(recovery).recover(9L);order.verify(leases).complete(c);
    }
}

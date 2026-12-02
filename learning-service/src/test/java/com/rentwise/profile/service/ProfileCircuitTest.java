package com.rentwise.profile.service;

import com.alibaba.csp.sentinel.slots.block.degrade.DegradeRuleManager;
import com.rentwise.common.exception.DomainException;
import com.rentwise.common.exception.CommittedSyncException;
import com.rentwise.plan.service.PlanFacade;
import com.rentwise.training.dto.DiagnosisFinishResult;
import com.rentwise.training.service.DiagnosisPersistenceService;
import com.rentwise.training.service.DiagnosisWorkflowService;
import com.rentwise.training.service.TrainingSnapshotService;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import java.util.List;
import java.util.Optional;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;

class ProfileCircuitTest {
    @Test
    void missingProfileAndRefusedSyncUseOneCircuitWithHalfOpenProbe() throws Exception {
        var builder = RestClient.builder();
        var server = MockRestServiceServer.bindTo(builder).build();
        var snapshots = mock(TrainingSnapshotService.class);
        when(snapshots.build(1L)).thenReturn(new TrainingSnapshotService.ProfileSnapshot(1L, List.of(), List.of()));
        var facade = new RemoteProfileFacade(snapshots, builder.build(), Optional.of(new ProfileCircuit(2, 1)));
        var committed = mock(DiagnosisPersistenceService.class);
        when(committed.finishAndEnqueue(1L, 7L)).thenReturn(new DiagnosisFinishResult(7L, 1L, false));
        var plans = mock(PlanFacade.class);
        var workflow = new DiagnosisWorkflowService(committed, facade, plans);
        try {
            for (int i = 0; i < 3; i++) {
                server.reset();
                server.expect(requestTo("/internal/profiles/1")).andRespond(withStatus(HttpStatus.NOT_FOUND));
                status(() -> facade.getProfile(1L), HttpStatus.NOT_FOUND);
                server.verify();
            }
            // A POST 404 is a synchronization failure. Both it and a malformed read ack count.
            server.reset();
            server.expect(requestTo("/internal/profiles/1/sync")).andRespond(withStatus(HttpStatus.NOT_FOUND));
            server.expect(requestTo("/internal/profiles/1")).andRespond(withStatus(HttpStatus.OK)
                    .contentType(MediaType.APPLICATION_JSON).body("{}"));
            status(() -> facade.initializeFromDiagnosis(1L), HttpStatus.BAD_GATEWAY);
            status(() -> facade.getProfile(1L), HttpStatus.BAD_GATEWAY);
            server.verify();
            server.reset(); // No HTTP request is permitted while open.
            status(() -> facade.getProfile(1L), HttpStatus.SERVICE_UNAVAILABLE);
            assertThatThrownBy(() -> workflow.finish(1L, 7L)).isInstanceOfSatisfying(
                    CommittedSyncException.class, error -> assertThat(error.status()).isEqualTo(HttpStatus.SERVICE_UNAVAILABLE));
            verify(committed).finishAndEnqueue(1L, 7L);
            verifyNoInteractions(plans);
            Thread.sleep(1100);
            server.expect(requestTo("/internal/profiles/1")).andRespond(withStatus(HttpStatus.BAD_GATEWAY));
            status(() -> facade.getProfile(1L), HttpStatus.BAD_GATEWAY);
            status(() -> facade.getProfile(1L), HttpStatus.SERVICE_UNAVAILABLE);
            server.verify();
            Thread.sleep(1100);
            server.reset();
            server.expect(requestTo("/internal/profiles/1")).andRespond(withStatus(HttpStatus.NOT_FOUND));
            server.expect(requestTo("/internal/profiles/1")).andRespond(withStatus(HttpStatus.NOT_FOUND));
            status(() -> facade.getProfile(1L), HttpStatus.NOT_FOUND);
            status(() -> facade.getProfile(1L), HttpStatus.NOT_FOUND);
            server.verify();
        } finally {
            DegradeRuleManager.loadRules(List.of());
        }
    }

    private static void status(Runnable operation, HttpStatus expected) {
        assertThatThrownBy(operation::run).isInstanceOfSatisfying(DomainException.class,
                error -> assertThat(error.status()).isEqualTo(expected));
    }
}

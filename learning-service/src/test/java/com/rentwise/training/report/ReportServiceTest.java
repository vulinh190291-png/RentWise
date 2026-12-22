package com.rentwise.training.report;

import com.rentwise.common.exception.DomainException;
import com.rentwise.profile.dto.TopicMasteryView;
import com.rentwise.profile.dto.UserProfileResponse;
import com.rentwise.training.domain.RiskTopic;
import com.rentwise.training.report.ReportStore.Target;
import org.apache.seata.core.context.RootContext;
import org.apache.seata.core.model.GlobalStatus;
import org.apache.seata.tm.api.GlobalTransaction;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import java.util.Arrays;
import java.util.List;
import java.util.Optional;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.*;
import static org.springframework.test.web.client.response.MockRestResponseCreators.*;

class ReportServiceTest {
    final ReportStore store = mock(ReportStore.class);
    final Target target = new Target(10, 25, 16);
    final RestClient.Builder builder = RestClient.builder().baseUrl("http://profile-service");
    final MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();
    final ReportService service = new ReportService(store, Optional.of(builder.build()), true);
    final String path = "http://profile-service/internal/profiles/10/assessments/25/snapshot?revision=16";
    final List<TopicMasteryView> topics = Arrays.stream(RiskTopic.values())
            .map(t -> new TopicMasteryView(t, t.name(), 50, "NORMAL", 0, null)).toList();

    @AfterEach
    void cleanContext() {
        assertThat(RootContext.getXID()).isNull();
        server.verify();
    }

    @Test
    void rejectsAnyOtherUserVersionOrTopicSet() {
        assertThat(ReportService.verified(target, new UserProfileResponse(10L, topics, 16)).profileRevision()).isEqualTo(16);
        for (var invalid : List.of(new UserProfileResponse(10L, topics, 17),
                new UserProfileResponse(10L, topics, 15), new UserProfileResponse(11L, topics, 16),
                new UserProfileResponse(10L, topics.subList(1, 5), 16),
                new UserProfileResponse(10L, java.util.Collections.nCopies(5, topics.get(0)), 16))) {
            assertThatThrownBy(() -> ReportService.verified(target, invalid)).isInstanceOf(DomainException.class);
        }
    }

    GlobalTransaction transaction(GlobalStatus status) throws Exception {
        var tx = mock(GlobalTransaction.class);
        doAnswer(call -> { RootContext.bind("fixture"); return null; }).when(tx).begin(anyInt(),anyString());
        when(tx.getXid()).thenReturn("fixture");
        when(tx.getLocalStatus()).thenReturn(status);
        return tx;
    }

    @Test
    void uncertainCommitNeverConfirmsOrRollsBackAgain() throws Exception {
        var tx = transaction(GlobalStatus.CommitRetrying);
        var body = new com.fasterxml.jackson.databind.ObjectMapper()
                .writeValueAsString(new UserProfileResponse(10L, topics, 16));
        server.expect(requestTo(path)).andExpect(header("TX_XID","fixture"))
                .andRespond(withSuccess(body, org.springframework.http.MediaType.APPLICATION_JSON));
        assertThatThrownBy(() -> service.archive(target, tx))
                .isInstanceOfSatisfying(DomainException.class, ex -> assertThat(ex.status()).isEqualTo(HttpStatus.ACCEPTED));
        verify(tx).commit();
        verify(tx, never()).rollback();
        verify(store, never()).confirm(any());
    }

    @Test
    void behindAndAheadAreDifferentFailuresAndBothRollback() throws Exception {
        for (HttpStatus status : List.of(HttpStatus.TOO_EARLY, HttpStatus.CONFLICT))
            server.expect(requestTo(path)).andRespond(withStatus(status));
        for (HttpStatus status : List.of(HttpStatus.TOO_EARLY, HttpStatus.CONFLICT)) {
            var tx = transaction(GlobalStatus.Rollbacked);
            assertThatThrownBy(() -> service.archive(target, tx))
                    .isInstanceOfSatisfying(DomainException.class, ex -> assertThat(ex.status()).isEqualTo(status));
            verify(tx).rollback();
            verify(tx, never()).commit();
            assertThat(RootContext.getXID()).isNull();
        }
    }
}

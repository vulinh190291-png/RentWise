package com.rentwise.training.report;

import com.rentwise.common.exception.DomainException;
import com.rentwise.profile.dto.TopicMasteryView;
import com.rentwise.profile.dto.UserProfileResponse;
import com.rentwise.training.domain.RiskTopic;
import com.rentwise.training.report.ReportStore.Target;
import org.apache.seata.core.context.RootContext;
import org.apache.seata.core.model.GlobalStatus;
import org.apache.seata.tm.api.GlobalTransaction;
import org.apache.seata.tm.api.GlobalTransactionContext;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpMethod;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;

import java.util.EnumSet;
import java.util.List;
import java.util.Optional;

import static org.springframework.http.HttpStatus.*;

@Service
public class ReportService {
    public record View(long sessionId, long profileRevision, List<TopicMasteryView> topics) {}

    private final ReportStore store;
    private final RestClient client;
    private static final String SNAPSHOT =
            "/internal/profiles/{userId}/assessments/{sessionId}/snapshot?revision={version}";

    ReportService(ReportStore store, @Qualifier("profileRestClient") Optional<RestClient> profile,
                  @Value("${seata.enabled:false}") boolean enabled) {
        this.store = store;
        this.client = enabled ? profile.orElse(null) : null;
    }

    private ReportStore.State inspect(long user, long session) {
        if (RootContext.inGlobalTransaction()) {
            RootContext.unbind();
            throw ReportStore.disabled();
        }
        if (client == null) throw ReportStore.disabled();
        if (session <= 0) throw new DomainException(BAD_REQUEST, "Invalid session");
        return store.read(user, session);
    }

    public View get(long user, long session) {
        var state = inspect(user, session);
        if (!state.saved()) throw new DomainException(NOT_FOUND, "Report not saved");
        return snapshot(state.target(), null);
    }

    public View save(long user, long session) {
        var state = inspect(user, session);
        if (state.saved()) return snapshot(state.target(), null);
        Target target = state.target();
        archive(target, GlobalTransactionContext.createNew());
        // Lost acknowledgements must never make a phase-one row visible.
        try {
            store.confirm(target);
        } catch (RuntimeException ex) {
            throw ReportStore.pending();
        }
        return get(user, session);
    }

    // This method owns the global transaction. Neither a read nor a normal answer joins it.
    void archive(Target target, GlobalTransaction tx) {
        try {
            try {
                tx.begin(30000, "assessment-report");
            } catch (Exception ex) {
                throw ReportStore.disabled();
            }
            try {
                if (tx.getXid() == null || !tx.getXid().equals(RootContext.getXID())) throw ReportStore.disabled();
                store.prepare(target);
                snapshot(target, tx.getXid());
            } catch (RuntimeException failure) {
                try {
                    tx.rollback();
                } catch (Exception uncertain) {
                    throw ReportStore.pending();
                }
                if (tx.getLocalStatus() != GlobalStatus.Rollbacked) throw ReportStore.pending();
                if (failure instanceof DomainException domain) throw domain;
                throw unavailable();
            }
            // Never send rollback after losing a commit reply. Leave the row gated for reconciliation.
            try {
                tx.commit();
            } catch (Exception uncertain) {
                throw ReportStore.pending();
            }
            if (tx.getLocalStatus() != GlobalStatus.Committed) throw ReportStore.pending();
        } finally {
            if (RootContext.inGlobalTransaction()) RootContext.unbind();
        }
    }

    private View snapshot(Target target, String xid) {
        try {
            var request = client.method(xid == null ? HttpMethod.GET : HttpMethod.POST)
                    .uri(SNAPSHOT, target.userId(), target.sessionId(), target.revision());
            if (xid != null) request.header(RootContext.KEY_XID, xid);
            var response = request.retrieve().toEntity(UserProfileResponse.class);
            if (response.getStatusCode().value() != 200) throw unavailable();
            return verified(target, response.getBody());
        } catch (RestClientResponseException ex) {
            int code = ex.getStatusCode().value();
            if (xid != null && code == 409) throw new DomainException(CONFLICT, "Profile revision mismatch");
            if (xid != null && code == 425) throw new DomainException(TOO_EARLY, "Profile not synchronized");
            if (xid == null && code == 404) throw ReportStore.pending();
            throw unavailable();
        } catch (DomainException ex) {
            throw ex;
        } catch (RuntimeException ex) {
            throw unavailable();
        }
    }

    static View verified(Target target, UserProfileResponse result) {
        var required = EnumSet.allOf(RiskTopic.class);
        if (result == null || !Long.valueOf(target.userId()).equals(result.userId())
                || result.snapshotVersion() != target.revision() || result.topics() == null
                || result.topics().size() != required.size()) throw unavailable();
        for (var topic : result.topics()) {
            if (topic == null || !required.remove(topic.topic()) || topic.topicName() == null
                    || topic.topicName().isBlank() || topic.masteryScore() < 0 || topic.masteryScore() > 100) {
                throw unavailable();
            }
        }
        return new View(target.sessionId(), target.revision(), List.copyOf(result.topics()));
    }

    private static DomainException unavailable() {
        return new DomainException(BAD_GATEWAY, "Unable to verify assessment snapshot");
    }
}

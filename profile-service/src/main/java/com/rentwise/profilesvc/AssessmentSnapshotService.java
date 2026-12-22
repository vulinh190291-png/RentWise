package com.rentwise.profilesvc;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.rentwise.profilesvc.ProfileSnapshotService.ProfileView;
import com.rentwise.profilesvc.ProfileSnapshotService.TopicView;
import jakarta.persistence.EntityManager;
import org.apache.seata.core.context.RootContext;
import org.apache.seata.rm.datasource.ConnectionProxy;
import org.hibernate.Session;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

@Service
public class AssessmentSnapshotService {
    private final ProfileSnapshotService profiles;
    private final ProfileSyncCheckpointRepository checkpoints;
    private final EntityManager entities;
    private final ObjectMapper mapper;

    AssessmentSnapshotService(ProfileSnapshotService profiles, ProfileSyncCheckpointRepository checkpoints,
                              EntityManager entities, ObjectMapper mapper) {
        this.profiles = profiles;
        this.checkpoints = checkpoints;
        this.entities = entities;
        this.mapper = mapper;
    }

    @Transactional(readOnly = true)
    public ProfileView read(Long userId, Long sessionId, long revision) {
        var snapshot = entities.find(AssessmentSnapshot.class, sessionId);
        if (snapshot == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Snapshot not found");
        }
        return decode(snapshot, userId, revision);
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public ProfileView archive(Long userId, Long sessionId, long revision) {
        if (!RootContext.inGlobalTransaction()) {
            throw unavailable();
        }
        // Do not make a local-only write if the datasource proxy was disabled or failed to install.
        entities.unwrap(Session.class).doWork(connection -> {
            if (!(connection instanceof ConnectionProxy)) {
                throw unavailable();
            }
        });
        // The same user lock protects ProfileSnapshotService.sync. Read the five rows only after
        // acquiring it. A previously archived session remains readable when the live profile advances.
        var checkpoint = checkpoints.lockUser(userId);
        var existing = entities.find(AssessmentSnapshot.class, sessionId);
        if (existing != null) {
            return decode(existing, userId, revision);
        }
        if (checkpoint == null || checkpoint.getLastAnswerId() < revision) {
            throw pending();
        }
        if (checkpoint.getLastAnswerId() != revision) {
            throw conflict();
        }
        ProfileView view;
        try {
            view = profiles.getProfile(userId);
        } catch (ResponseStatusException ex) {
            if (ex.getStatusCode().value() == 404) {
                throw pending();
            }
            throw ex;
        }
        if (!userId.equals(view.userId()) || view.snapshotVersion() != revision) {
            throw conflict();
        }
        try {
            entities.persist(new AssessmentSnapshot(sessionId, userId, revision, mapper.writeValueAsString(view.topics())));
            entities.flush();
        } catch (JsonProcessingException ex) {
            throw unavailable();
        }
        return view;
    }

    private ProfileView decode(AssessmentSnapshot row, Long userId, long revision) {
        if (!row.matches(userId, revision)) {
            throw conflict();
        }
        try {
            List<TopicView> topics = mapper.readValue(row.topics(), new TypeReference<>() {});
            if (topics == null || topics.size() != ProfileSnapshotService.TOPICS.size()
                    || !topics.stream().map(TopicView::topic).toList().equals(ProfileSnapshotService.TOPICS)) {
                throw unavailable();
            }
            return new ProfileView(userId, topics, revision);
        } catch (JsonProcessingException ex) {
            throw unavailable();
        }
    }

    private static ResponseStatusException pending() {
        return new ResponseStatusException(HttpStatus.TOO_EARLY, "Assessment profile pending");
    }

    private static ResponseStatusException conflict() {
        return new ResponseStatusException(HttpStatus.CONFLICT, "Assessment snapshot version mismatch");
    }

    private static ResponseStatusException unavailable() {
        return new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Snapshot archive unavailable");
    }
}

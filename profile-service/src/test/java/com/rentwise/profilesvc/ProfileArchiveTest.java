package com.rentwise.profilesvc;

import org.junit.jupiter.api.Test;
import org.apache.seata.core.context.RootContext;
import org.hibernate.Session;
import org.hibernate.jdbc.Work;
import jakarta.persistence.EntityManager;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import java.util.UUID;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

class ProfileArchiveTest {
    private static final String PATH = "/internal/profiles/8/assessments/91/snapshot?revision=16";
    private final String key = UUID.randomUUID().toString();
    private final ProfileSnapshotService profiles = mock(ProfileSnapshotService.class);
    private static final String TX = "192.0.2.1:18991:999";
    private final AssessmentSnapshotService snapshots = mock(AssessmentSnapshotService.class);
    private final MockMvc mvc = controller(true);

    private MockMvc controller(boolean enabled) {
        return MockMvcBuilders.standaloneSetup(
                new ProfileInternalController(profiles, key, snapshots, enabled, 18991)).build();
    }

    @Test void everyArchiveRequestChecksInternalCredentialsBeforeAccess() throws Exception {
        mvc.perform(get(PATH)).andExpect(status().isUnauthorized());
        mvc.perform(post(PATH).header("X-Internal-Key", "wrong")).andExpect(status().isUnauthorized());
        verifyNoInteractions(profiles, snapshots);
    }

    @Test void cannotBypassDisabledModeOrMissingTransaction() throws Exception {
        controller(false).perform(post(PATH).header("X-Internal-Key", key).header("TX_XID", TX))
                .andExpect(status().isServiceUnavailable());
        mvc.perform(post(PATH).header("X-Internal-Key", key)).andExpect(status().isBadRequest());
        for (String wrong : new String[]{"untrusted", "127.0.0.1:9999:1", TX + "," + TX}) {
            mvc.perform(post(PATH).header("X-Internal-Key", key).header("TX_XID", wrong))
                    .andExpect(status().isBadRequest());
        }
        mvc.perform(get(PATH).header("X-Internal-Key", key).header("TX_XID", TX))
                .andExpect(status().isBadRequest());
        verifyNoInteractions(snapshots);
        assertThat(RootContext.getXID()).isNull();
    }

    @Test void bindOnlyDuringAuthenticatedWriteAndAlwaysCleanUp() throws Exception {
        when(snapshots.archive(8L, 91L, 16L)).thenAnswer(inv -> {
            assertThat(RootContext.getXID()).isEqualTo(TX);
            return view(16);
        }).thenThrow(new IllegalStateException("Synthetic failure"));
        mvc.perform(post(PATH).header("X-Internal-Key", key).header("TX_XID", TX))
                .andExpect(status().isOk()).andExpect(jsonPath("$.snapshotVersion").value(16))
                .andExpect(jsonPath("$.topics.length()").value(5));
        assertThat(RootContext.getXID()).isNull();
        mvc.perform(post(PATH).header("X-Internal-Key", key).header("TX_XID", TX))
                .andExpect(status().isServiceUnavailable());
        assertThat(RootContext.getXID()).isNull();
        when(snapshots.read(8L, 91L, 16L)).thenReturn(view(16));
        mvc.perform(get(PATH).header("X-Internal-Key", key)).andExpect(status().isOk());
    }

    private static ProfileSnapshotService.ProfileView view(long version) {
        var topics = ProfileSnapshotService.TOPICS.stream()
                .map(name -> new ProfileSnapshotService.TopicView(name, name, 50, "NORMAL", 1, "EASY")).toList();
        return new ProfileSnapshotService.ProfileView(8L, topics, version);
    }

    @Test void preserveExactVersionAfterLaterTrainingAndRefuseUnknownReconstruction() {
        var entities = mock(EntityManager.class);
        var session = mock(Session.class);
        when(entities.unwrap(Session.class)).thenReturn(session);
        var versions = mock(ProfileSyncCheckpointRepository.class);
        var checkpoint = new ProfileSyncCheckpoint(8L);
        var service = new AssessmentSnapshotService(profiles, versions, entities, new ObjectMapper());
        assertThatThrownBy(() -> service.archive(8L, 91L, 16L)).isInstanceOf(ResponseStatusException.class);
        RootContext.bind(TX);
        try {
            when(versions.lockUser(8L)).thenReturn(checkpoint);
            assertCode(() -> service.archive(8L, 91L, 16L), 425);
            checkpoint.advanceTo(16);
            when(profiles.getProfile(8L)).thenReturn(view(16));
            assertThat(service.archive(8L, 91L, 16L)).isEqualTo(view(16));
            var saved = org.mockito.ArgumentCaptor.forClass(AssessmentSnapshot.class);
            verify(entities).persist(saved.capture());
            when(entities.find(AssessmentSnapshot.class, 91L)).thenReturn(saved.getValue());
            checkpoint.advanceTo(17);
            when(profiles.getProfile(8L)).thenReturn(view(17));
            assertThat(service.archive(8L, 91L, 16L)).isEqualTo(view(16));
            assertCode(() -> service.archive(8L, 92L, 16L), 409);
            verify(entities, times(1)).persist(any());
            verify(profiles, times(1)).getProfile(any());
        } finally {
            RootContext.unbind();
        }
        assertThat(service.read(8L, 91L, 16L)).isEqualTo(view(16));
        assertCode(() -> service.read(9L, 91L, 16L), 409);
        assertCode(() -> service.read(8L, 91L, 17L), 409);
        assertCode(() -> service.read(8L, 92L, 16L), 404);
    }

    @Test void noWriteWhenConnectionIsNotAnAtProxy() throws Exception {
        var entities = mock(EntityManager.class);
        var session = mock(Session.class);
        when(entities.unwrap(Session.class)).thenReturn(session);
        doAnswer(inv -> {
            inv.<Work>getArgument(0).execute(mock(java.sql.Connection.class));
            return null;
        }).when(session).doWork(any());
        var service = new AssessmentSnapshotService(profiles, mock(ProfileSyncCheckpointRepository.class), entities, new ObjectMapper());
        RootContext.bind(TX);
        try {
            assertCode(() -> service.archive(8L, 91L, 16L), 503);
            verify(entities, never()).persist(any());
        } finally {
            RootContext.unbind();
        }
    }

    private static void assertCode(Runnable action, int expected) {
        assertThatThrownBy(action::run).isInstanceOfSatisfying(ResponseStatusException.class,
                e -> assertThat(e.getStatusCode().value()).isEqualTo(expected));
    }
}

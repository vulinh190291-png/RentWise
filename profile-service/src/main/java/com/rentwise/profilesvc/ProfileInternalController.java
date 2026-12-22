package com.rentwise.profilesvc;

import org.apache.seata.core.context.RootContext;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

@RestController
@RequestMapping("/internal/profiles")
public class ProfileInternalController {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(ProfileInternalController.class);

    private final ProfileSnapshotService service;
    private final String internalKey;
    private final AssessmentSnapshotService snapshots;
    private final boolean seataEnabled;
    private final int tcPort;
    private static final String SNAPSHOT_PATH = "/{userId}/assessments/{sessionId}/snapshot";

    public ProfileInternalController(
            ProfileSnapshotService service,
            @Value("${rentwise.internal-key}") String internalKey,
            AssessmentSnapshotService snapshots,
            @Value("${seata.enabled:false}") boolean seataEnabled,
            @Value("${RW_SEATA_PORT:18991}") int tcPort
    ) {
        if (internalKey.isBlank()) {
            throw new IllegalArgumentException(
                    "INTERNAL_API_KEY must not be blank"
            );
        }

        this.service = service;
        this.internalKey = internalKey;
        this.snapshots = snapshots;
        this.seataEnabled = seataEnabled;
        this.tcPort = tcPort;
    }

    @PostMapping("/{userId}/sync")
    public ProfileSnapshotService.ProfileView sync(
            @RequestHeader(value = "X-Internal-Key", required = false)
            String key,
            @PathVariable Long userId,
            @RequestBody ProfileSnapshot snapshot
    ) {
        verify(key);
        try {
            return service.sync(userId, snapshot);
        } catch (RuntimeException ex) {
            // Correlation without headers, payloads, SQL text or exception messages.
            log.warn("Profile sync failed userId={} revision={} failureType={}",userId,
                    snapshot == null ? null : snapshot.snapshotVersion(), ex.getClass().getSimpleName());
            throw ex;
        }
    }

    @GetMapping("/{userId}")
    public ProfileSnapshotService.ProfileView get(
            @RequestHeader(value = "X-Internal-Key", required = false)
            String key,
            @PathVariable Long userId
    ) {
        verify(key);
        return service.getProfile(userId);
    }

    @GetMapping(SNAPSHOT_PATH)
    public ProfileSnapshotService.ProfileView snapshot(
            @RequestHeader(value = "X-Internal-Key", required = false) String key,
            @RequestHeader(value = RootContext.KEY_XID, required = false) String xid,
            @PathVariable Long userId, @PathVariable Long sessionId, @RequestParam long revision) {
        verify(key);
        validateTarget(userId, sessionId, revision);
        if (xid != null) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Read outside a transaction");
        }
        return snapshots.read(userId, sessionId, revision);
    }

    @PostMapping(SNAPSHOT_PATH)
    public ProfileSnapshotService.ProfileView archive(
            @RequestHeader(value = "X-Internal-Key", required = false) String key,
            @RequestHeader(value = RootContext.KEY_XID, required = false) String xid,
            @PathVariable Long userId, @PathVariable Long sessionId, @RequestParam long revision) {
        verify(key);
        validateTarget(userId, sessionId, revision);
        if (!seataEnabled) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Archive disabled");
        }
        // TC may encode a different network interface than its listen address in the XID.
        // This value is never used to select a network endpoint.
        if (xid == null || !xid.matches("(?:[0-9]{1,3}\\.){3}[0-9]{1,3}:" + tcPort + ":[1-9][0-9]{0,18}")) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Missing or invalid transaction");
        }
        RootContext.bind(xid);
        try {
            return snapshots.archive(userId, sessionId, revision);
        } catch (ResponseStatusException ex) {
            throw ex;
        } catch (RuntimeException ex) {
            // Do not include transaction IDs, SQL, data or credentials in responses or application logs.
            log.warn("Snapshot archive failed failureType={}", ex.getClass().getSimpleName());
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Snapshot archive unavailable");
        } finally {
            RootContext.unbind();
        }
    }

    private static void validateTarget(Long userId, Long sessionId, long revision) {
        if (userId <= 0 || sessionId <= 0 || revision <= 0) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid snapshot target");
        }
    }

    private void verify(String key) {
        if (RootContext.inGlobalTransaction()) {
            RootContext.unbind();
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Unexpected transaction context");
        }
        byte[] expected = internalKey.getBytes(
                StandardCharsets.UTF_8
        );

        byte[] actual = (key == null ? "" : key)
                .getBytes(StandardCharsets.UTF_8);

        if (!MessageDigest.isEqual(expected, actual)) {
            throw new ResponseStatusException(
                    HttpStatus.UNAUTHORIZED,
                    "Invalid internal credentials"
            );
        }
    }
}

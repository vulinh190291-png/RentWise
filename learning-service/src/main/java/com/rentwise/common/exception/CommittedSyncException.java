package com.rentwise.common.exception;

import org.springframework.http.HttpStatus;

/** The local transaction has committed. Never imply that the caller must submit new facts. */
public class CommittedSyncException extends DomainException {
    private static final org.slf4j.Logger log=org.slf4j.LoggerFactory.getLogger(CommittedSyncException.class);
    public CommittedSyncException(RuntimeException cause) {
        super(cause instanceof DomainException d && (d.status()==HttpStatus.BAD_GATEWAY || d.status()==HttpStatus.GATEWAY_TIMEOUT)
                ? d.status() : HttpStatus.SERVICE_UNAVAILABLE,
                "Answers are saved; profile or recommendation recovery is pending. Retry the same completion request.");
        initCause(cause);
        log.warn("Post-commit recovery pending status={} failureType={}",status().value(),cause.getClass().getSimpleName());
    }
}

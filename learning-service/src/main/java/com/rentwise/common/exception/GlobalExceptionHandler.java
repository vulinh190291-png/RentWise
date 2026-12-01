package com.rentwise.common.exception;

import com.rentwise.common.response.ApiResponse;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(CommittedSyncException.class)
    ResponseEntity<ApiResponse<RecoveryState>> handleCommitted(CommittedSyncException ex) {
        return ResponseEntity.status(ex.status()).body(new ApiResponse<>(false,
                new RecoveryState(true,"PENDING","REPLAY_SAME_REQUEST_OR_RECOVER_OUTBOX"),ex.getMessage()));
    }

    record RecoveryState(boolean factsCommitted,String syncStatus,String recoveryAction) {}

    @ExceptionHandler(DomainException.class)
    ResponseEntity<ApiResponse<Void>> handleDomain(DomainException ex) {
        return ResponseEntity.status(ex.status()).body(ApiResponse.error(ex.getMessage()));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    ResponseEntity<ApiResponse<Void>> handleValidation(MethodArgumentNotValidException ex) {
        String message = ex.getBindingResult().getFieldErrors().stream()
                .findFirst()
                .map(error -> error.getField() + ": " + error.getDefaultMessage())
                .orElse("Validation failed");
        return ResponseEntity.badRequest().body(ApiResponse.error(message));
    }
}

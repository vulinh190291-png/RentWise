package com.rentwise.training.repository;

import com.rentwise.training.domain.DiagnosisSession;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import jakarta.persistence.LockModeType;

import java.util.Optional;

public interface DiagnosisSessionRepository extends JpaRepository<DiagnosisSession, Long> {
    Optional<DiagnosisSession> findByIdAndUserId(Long id, Long userId);
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select s from DiagnosisSession s where s.id = :id and s.userId = :userId")
    Optional<DiagnosisSession> lockOwned(@Param("id") Long id, @Param("userId") Long userId);
}

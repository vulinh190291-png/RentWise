package com.rentwise.training.repository;

import com.rentwise.training.domain.TrainingAnswerSubmission;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;
import java.util.List;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface TrainingAnswerSubmissionRepository
        extends JpaRepository<TrainingAnswerSubmission, Long> {

    @Query("select distinct s.selectedClarify from TrainingAnswerSubmission s where s.userId = :owner and s.answerId = :answer and s.caseId = :caseId")
    List<Boolean> originalSelections(@Param("owner") long owner, @Param("answer") long answer, @Param("caseId") long caseId);

    Optional<TrainingAnswerSubmission> findByUserIdAndRequestId(
            Long userId,
            String requestId
    );
}

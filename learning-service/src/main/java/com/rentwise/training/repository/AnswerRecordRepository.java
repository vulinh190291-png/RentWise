package com.rentwise.training.repository;

import com.rentwise.training.domain.*;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import java.util.Optional;
import java.util.List;

public interface AnswerRecordRepository extends JpaRepository<AnswerRecord, Long>, JpaSpecificationExecutor<AnswerRecord> {
    Optional<AnswerRecord> findByUserIdAndId(Long userId, Long id);
    interface Counts {
        long getTotal();
        long getRightCount();
    }
    @Query("select count(a) as total, coalesce(sum(case when a.correct = true then 1 else 0 end),0) as rightCount from AnswerRecord a where a.userId = :owner")
    Counts historyCounts(@Param("owner") long owner);
    List<AnswerRecord> findByUserIdAndTopicOrderByAnsweredAtDescIdDesc(Long userId, RiskTopic topic, Pageable pageable);
    List<AnswerRecord> findByUserIdOrderByAnsweredAtDescIdDesc(Long userId, Pageable pageable);
    long countBySessionId(Long sessionId);
    Optional<AnswerRecord> findBySessionIdAndCaseId(Long sessionId, Long caseId);
    boolean existsBySessionIdAndCaseId(Long sessionId, Long caseId);
    List<AnswerRecord> findBySessionId(Long sessionId);
}

package com.rentwise.plan.repository;

import com.rentwise.plan.domain.TrainingPlan;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface TrainingPlanRepository extends JpaRepository<TrainingPlan, Long> {
    Optional<TrainingPlan> findByUserId(Long userId);
    long countByUserId(Long userId);

    @Modifying
    @Query(value="""
        INSERT INTO training_plan(user_id,focus_topic,preferred_difficulty,updated_at,profile_revision)
        VALUES (:user,:topic,:difficulty,CURRENT_TIMESTAMP(6),:revision)
        ON DUPLICATE KEY UPDATE
          focus_topic=CASE WHEN profile_revision<=VALUES(profile_revision) THEN VALUES(focus_topic) ELSE focus_topic END,
          preferred_difficulty=CASE WHEN profile_revision<=VALUES(profile_revision) THEN VALUES(preferred_difficulty) ELSE preferred_difficulty END,
          updated_at=CASE WHEN profile_revision<=VALUES(profile_revision) THEN VALUES(updated_at) ELSE updated_at END,
          profile_revision=GREATEST(profile_revision,VALUES(profile_revision))
        """,nativeQuery=true)
    void upsertCurrent(@Param("user") Long user,@Param("topic") String topic,
                       @Param("difficulty") String difficulty,@Param("revision") long revision);
}

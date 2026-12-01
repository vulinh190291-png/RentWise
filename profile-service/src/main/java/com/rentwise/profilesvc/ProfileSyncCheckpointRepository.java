package com.rentwise.profilesvc;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
import jakarta.persistence.LockModeType;

public interface ProfileSyncCheckpointRepository
        extends JpaRepository<ProfileSyncCheckpoint, Long> {
    @Modifying
    @Query(value="INSERT INTO profile_sync_checkpoint(user_id,last_answer_id,row_version) VALUES (:user,0,0) ON DUPLICATE KEY UPDATE user_id=user_id",nativeQuery=true)
    void ensureRow(@Param("user") Long user);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select c from ProfileSyncCheckpoint c where c.userId=:user")
    ProfileSyncCheckpoint lockUser(@Param("user") Long user);

    @Query("select c.lastAnswerId from ProfileSyncCheckpoint c where c.userId=:user")
    java.util.Optional<Long> acceptedVersion(@Param("user") Long user);
}

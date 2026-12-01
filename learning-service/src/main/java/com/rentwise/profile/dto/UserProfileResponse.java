package com.rentwise.profile.dto;

import java.util.List;

public record UserProfileResponse(Long userId, List<TopicMasteryView> topics, long snapshotVersion) {
    public UserProfileResponse(Long userId, List<TopicMasteryView> topics) { this(userId, topics, 0L); }
}

package com.rentwise.profile.sync;

import com.rentwise.plan.service.PlanFacade;
import com.rentwise.profile.service.ProfileFacade;
import org.springframework.stereotype.Service;

@Service
public class LearningRecoveryService {
    private final ProfileFacade profiles;
    private final PlanFacade plans;
    public LearningRecoveryService(ProfileFacade profiles,PlanFacade plans){this.profiles=profiles;this.plans=plans;}
    public void recover(Long userId) {
        profiles.initializeFromDiagnosis(userId); // fresh committed revision, not a cached payload
        plans.initializePlan(userId);            // DONE requires both mastery and the plan
    }
}

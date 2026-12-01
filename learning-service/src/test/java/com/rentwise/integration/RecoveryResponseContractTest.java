package com.rentwise.integration;

import com.rentwise.common.exception.*;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

class RecoveryResponseContractTest {
    @RestController static class Fixture {
        @GetMapping("/fixture/{code}") public void call(@PathVariable int code) {
            if(code==404)throw new DomainException(HttpStatus.NOT_FOUND,"missing");
            if(code==503)throw new CommittedSyncException(new IllegalStateException("secret must not appear"));
            throw new CommittedSyncException(new DomainException(HttpStatus.valueOf(code),"secret must not appear"));
        }
    }
    @Test void committedFailureRetainsNonSuccessAndExplainsRecoverableState() throws Exception {
        var mvc=MockMvcBuilders.standaloneSetup(new Fixture()).setControllerAdvice(new GlobalExceptionHandler()).build();
        for(int code:new int[]{502,503,504})mvc.perform(get("/fixture/"+code)).andExpect(status().is(code))
            .andExpect(jsonPath("$.success").value(false)).andExpect(jsonPath("$.data.factsCommitted").value(true))
            .andExpect(jsonPath("$.data.syncStatus").value("PENDING"))
            .andExpect(content().string(org.hamcrest.Matchers.not(org.hamcrest.Matchers.containsString("secret"))));
    }
    @Test void precommitDomainErrorDoesNotClaimSavedFacts() throws Exception {
        var mvc=MockMvcBuilders.standaloneSetup(new Fixture()).setControllerAdvice(new GlobalExceptionHandler()).build();
        mvc.perform(get("/fixture/404")).andExpect(status().isNotFound()).andExpect(jsonPath("$.data").doesNotExist());
    }
}

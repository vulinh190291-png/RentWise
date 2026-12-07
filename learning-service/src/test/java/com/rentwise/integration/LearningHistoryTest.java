package com.rentwise.integration;

import com.rentwise.training.domain.*;
import com.rentwise.training.dto.AnswerResult;
import com.rentwise.training.repository.*;
import com.rentwise.security.JwtService;
import com.rentwise.user.domain.*;
import com.rentwise.user.repository.UserRepository;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.Transactional;
import java.util.UUID;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Transactional
class LearningHistoryTest {
    @Autowired MockMvc http;
    @Autowired UserRepository users;
    @Autowired JwtService jwt;
    @Autowired AnswerRecordRepository answers;
    @Autowired TrainingCaseRepository cases;
    @Autowired TrainingAnswerSubmissionRepository submissions;
    @Autowired JdbcTemplate jdbc;
    private static final String PATH = "/api/learning/history";

    private UserAccount user() { return users.saveAndFlush(new UserAccount("b2_"+UUID.randomUUID(), "unused", UserRole.LEARNER,true)); }
    private AnswerRecord fact(long user, long caseId, AnswerSource source, boolean correct, boolean known) {
        var record = new AnswerRecord(user, null, caseId, RiskTopic.COST_BEARING, Difficulty.EASY, correct, source);
        if (known) record.recordSelection(false);
        return answers.saveAndFlush(record);
    }

    @Test void ownershipFiltersStableOrderAndHistoricalUnknowns() throws Exception {
        var me = user(); var other = user();
        var auth = "Bearer "+jwt.generateToken(me);
        long caseId = cases.findAll().get(0).getId();
        var a = fact(me.getId(), caseId, AnswerSource.TRAINING, false, true);
        var b = fact(me.getId(), 999999L, AnswerSource.ASSESSMENT, false, false);
        var c = fact(me.getId(), caseId, AnswerSource.TRAINING, true, false);
        var foreign = fact(other.getId(), caseId, AnswerSource.DIAGNOSIS, false, true);
        submissions.saveAndFlush(new TrainingAnswerSubmission(me.getId(), UUID.randomUUID().toString(), true,
                new AnswerResult(c.getId(), caseId, c.getTopic(), c.getDifficulty(), true)));
        jdbc.update("update answer_record set answered_at=? where user_id=?", java.sql.Timestamp.valueOf("2025-04-01 00:00:00"), me.getId());
        http.perform(get(PATH+"?size=1&page=1&correct=false").header("Authorization",auth))
            .andExpect(status().isOk()).andExpect(jsonPath("$.data.total").value(2))
            .andExpect(jsonPath("$.data.items[0].id").value(a.getId()));
        http.perform(get(PATH+"?source=ASSESSMENT&topic=COST_BEARING&correct=false").header("Authorization",auth))
            .andExpect(status().isOk()).andExpect(jsonPath("$.data.total").value(1))
            .andExpect(jsonPath("$.data.items[0].id").value(b.getId()));
        http.perform(get(PATH+"?topic=DEPOSIT_RETURN").header("Authorization",auth))
            .andExpect(status().isOk()).andExpect(jsonPath("$.data.items").isEmpty());
        http.perform(get(PATH+"/stats").header("Authorization",auth)).andExpect(status().isOk())
            .andExpect(jsonPath("$.data.total").value(3)).andExpect(jsonPath("$.data.correct").value(1))
            .andExpect(jsonPath("$.data.incorrect").value(2));
        http.perform(get(PATH+"/"+a.getId()).header("Authorization",auth)).andExpect(status().isOk())
            .andExpect(jsonPath("$.data.selectedClarify").value(false))
            .andExpect(jsonPath("$.data.currentCase.explanation").isString());
        http.perform(get(PATH+"/"+b.getId()).header("Authorization",auth)).andExpect(status().isOk())
            .andExpect(jsonPath("$.data.selectedClarify").isEmpty()).andExpect(jsonPath("$.data.currentCase").isEmpty());
        http.perform(get(PATH+"/"+c.getId()).header("Authorization",auth)).andExpect(status().isOk())
            .andExpect(jsonPath("$.data.selectedClarify").value(true));
        http.perform(get(PATH+"/"+foreign.getId()).header("Authorization",auth)).andExpect(status().isNotFound());
        http.perform(get(PATH+"/99999999").header("Authorization",auth)).andExpect(status().isNotFound());
    }

    @Test void emptyAndInvalidRequests() throws Exception {
        String auth="Bearer "+jwt.generateToken(user());
        for (String uri : new String[]{PATH, PATH+"/1", PATH+"/stats"}) {
            http.perform(get(uri)).andExpect(status().isUnauthorized());
            http.perform(get(uri+"?userId=1").header("Authorization",auth)).andExpect(status().isBadRequest());
        }
        for(String suffix: new String[]{"?page=-1","?page=10001","?page=no","?size=0","?size=51","?size=1&size=2",
                                         "?correct=maybe","?topic=OTHER","?source=TRAIN","?topic="}) {
            http.perform(get(PATH+suffix).header("Authorization",auth)).andExpect(status().isBadRequest());
        }
        http.perform(get(PATH).header("Authorization",auth)).andExpect(status().isOk())
            .andExpect(jsonPath("$.data.items").isEmpty()).andExpect(jsonPath("$.data.total").value(0));
        http.perform(get(PATH+"/stats").header("Authorization",auth)).andExpect(status().isOk())
            .andExpect(jsonPath("$.data.correct").value(0)).andExpect(jsonPath("$.data.total").value(0));
    }
}

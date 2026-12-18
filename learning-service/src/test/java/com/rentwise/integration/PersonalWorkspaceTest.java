package com.rentwise.integration;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.rentwise.security.JwtService;
import com.rentwise.user.domain.UserAccount;
import com.rentwise.user.domain.UserRole;
import com.rentwise.user.repository.UserRepository;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestInstance;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.autoconfigure.web.servlet.MockMvcPrint;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:personal;MODE=MySQL;DB_CLOSE_DELAY=-1;DB_CLOSE_ON_EXIT=FALSE",
        "spring.datasource.hikari.connection-init-sql=SET TIME ZONE '+08:00'"
})
@ActiveProfiles("test")
@AutoConfigureMockMvc(print = MockMvcPrint.NONE)
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class PersonalWorkspaceTest {
    private static final String F = "/api/me/favorites";
    private static final String R = "/api/me/reading-history";
    private static final String P = "/api/me/reading-preference";
    private static final String C = "/api/me/compare-plans";
    private static final String STORY = "/story/beijing";
    private static final String LIVING = "/living/room-to-breathe";

    @Autowired MockMvc http;
    @Autowired UserRepository users;
    @Autowired JwtService jwt;
    @Autowired JdbcTemplate db;
    @Autowired ObjectMapper mapper;

    @BeforeAll void h2Tables() {
        for (String table : List.of("personal_favorite", "personal_reading")) {
            db.execute("CREATE TABLE " + table + "(id BIGINT AUTO_INCREMENT PRIMARY KEY,user_id BIGINT NOT NULL REFERENCES users(id), "
                    + "content_type VARCHAR(8) NOT NULL,content_id VARCHAR(96) NOT NULL,updated_at TIMESTAMP(6) NOT NULL,"
                    + "UNIQUE(user_id,content_type,content_id))");
        }
        db.execute("CREATE TABLE personal_preference(user_id BIGINT PRIMARY KEY REFERENCES users(id),enabled BOOLEAN NOT NULL)");
        db.execute("CREATE TABLE personal_compare(id BIGINT AUTO_INCREMENT PRIMARY KEY,user_id BIGINT NOT NULL REFERENCES users(id),"
                + "left_slug VARCHAR(64),right_slug VARCHAR(64),pair_key VARCHAR(129),saved_at TIMESTAMP(6),UNIQUE(user_id,pair_key))");
    }

    private UserAccount user() {
        return users.saveAndFlush(new UserAccount("f_" + UUID.randomUUID(), "unused", UserRole.LEARNER, true));
    }

    private ResultActions call(UserAccount user, MockHttpServletRequestBuilder req) throws Exception {
        return http.perform(req.header("Authorization", "Bearer " + jwt.generateToken(user)));
    }

    private MockHttpServletRequestBuilder json(MockHttpServletRequestBuilder req, String body) {
        return req.contentType("application/json").content(body);
    }

    @Test void validatesRequestsAndRequiresAuthentication() throws Exception {
        var me = user();
        for (String path : List.of(F, R, C, P)) {
            http.perform(get(path)).andExpect(status().isUnauthorized());
            call(me, get(path + "?userId=1")).andExpect(status().isBadRequest());
            call(me, get(path)).andExpect(header().string("Cache-Control", containsString("no-store")));
        }
        for (String query : List.of("?page=-1", "?size=0", "?size=51", "?page=10001", "?type=other",
                "?type=story&type=living", "?type=")) {
            call(me, get(F + query)).andExpect(status().isBadRequest());
        }
        for (String ref : List.of("/city/beijing", "/story/unknown", "/living/https:example", "/story/" + "a".repeat(97))) {
            call(me, put(F + ref)).andExpect(status().isBadRequest());
            call(me, put(R + ref)).andExpect(status().isBadRequest());
        }
        call(me, json(put(F + STORY), "{\"userId\":42}")).andExpect(status().isBadRequest());
        for (String body : List.of("{}", "{\"enabled\":\"true\"}", "{\"enabled\":true,\"userId\":42}")) {
            call(me, json(put(P), body)).andExpect(status().isBadRequest());
        }
        for (String body : List.of("{}", "{\"left\":\"beijing\",\"right\":\"beijing\"}",
                "{\"left\":\"unknown\",\"right\":\"suzhou\"}", "{\"left\":1,\"right\":\"suzhou\"}",
                "{\"left\":\"shanghai\",\"right\":\"suzhou\",\"budget\":500}")) {
            call(me, json(post(C), body)).andExpect(status().isBadRequest());
        }
        call(me, delete(C + "/0")).andExpect(status().isBadRequest());
    }

    @Test void favoritesAreScopedAndPaginatedWithRetrySafeWrites() throws Exception {
        var a = user();
        var b = user();
        call(a, get(F + STORY)).andExpect(jsonPath("$.data.saved").value(false));
        race(() -> call(a, put(F + STORY)).andExpect(status().isOk()),
                () -> call(a, put(F + STORY)).andExpect(status().isOk()));
        call(a, get(F)).andExpect(jsonPath("$.data.total").value(1));
        call(a, put(F + LIVING)).andExpect(jsonPath("$.data.saved").value(true));
        call(a, get(F + "?type=story")).andExpect(jsonPath("$.data.total").value(1))
                .andExpect(jsonPath("$.data.items[0].type").value("story"));
        call(a, get(F + "?page=1&size=1")).andExpect(jsonPath("$.data.total").value(2))
                .andExpect(jsonPath("$.data.items[0].contentId").value("beijing"));
        call(b, get(F)).andExpect(jsonPath("$.data.total").value(0));
        call(b, put(F + STORY)).andExpect(status().isOk());
        call(b, delete(F + STORY)).andExpect(jsonPath("$.data.saved").value(false));
        call(a, get(F + STORY)).andExpect(jsonPath("$.data.saved").value(true));
        race(() -> call(a, delete(F + STORY)).andExpect(status().isOk()),
                () -> call(a, delete(F + STORY)).andExpect(status().isOk()));
        db.update("UPDATE personal_favorite SET content_id='retired' WHERE user_id=?", a.getId());
        call(a, delete(F + "/living/retired")).andExpect(status().isOk());
        call(a, get(F)).andExpect(jsonPath("$.data.total").value(0));
    }

    @Test void readingHonorsPreferenceAndOnlyClearsCurrentUser() throws Exception {
        var a = user();
        var b = user();
        call(a, get(P)).andExpect(jsonPath("$.data.enabled").value(false));
        call(a, put(R + STORY)).andExpect(jsonPath("$.data.recorded").value(false));
        call(a, get(R)).andExpect(jsonPath("$.data.items").isEmpty());
        for (var account : List.of(a, b)) {
            call(account, json(put(P), "{\"enabled\":true}")).andExpect(jsonPath("$.data.enabled").value(true));
            call(account, put(R + STORY)).andExpect(jsonPath("$.data.recorded").value(true));
        }
        db.update("UPDATE personal_reading SET updated_at=TIMESTAMP '2000-01-01 00:00:00' WHERE user_id=?", a.getId());
        call(a, put(R + LIVING)).andExpect(status().isOk());
        call(a, put(R + STORY)).andExpect(status().isOk());
        call(a, get(R)).andExpect(jsonPath("$.data.total").value(2)).andExpect(jsonPath("$.data.items[0].contentId").value("beijing"));
        call(a, get(R + "?type=living")).andExpect(jsonPath("$.data.total").value(1));
        call(a, json(put(P), "{\"enabled\":false}")).andExpect(status().isOk());
        call(a, put(R + "/story/shanghai")).andExpect(jsonPath("$.data.recorded").value(false));
        call(a, get(R)).andExpect(jsonPath("$.data.total").value(2));
        call(a, delete(R + LIVING)).andExpect(status().isOk());
        call(a, get(R)).andExpect(jsonPath("$.data.total").value(1));
        call(a, delete(R)).andExpect(status().isOk());
        call(a, get(R)).andExpect(jsonPath("$.data.total").value(0));
        call(b, get(R)).andExpect(jsonPath("$.data.total").value(1));
    }

    @Test void comparisonsRetainFirstOrientationAndDoNotTouchLearning() throws Exception {
        var a = user();
        var b = user();
        String ab = "{\"left\":\"shanghai\",\"right\":\"beijing\"}";
        String ba = "{\"left\":\"beijing\",\"right\":\"shanghai\"}";
        var same = race(() -> call(a, json(post(C), ab)).andExpect(status().isOk()),
                () -> call(a, json(post(C), ba)).andExpect(status().isOk()));
        assertThat(same.get(0)).isEqualTo(same.get(1));
        long id = mapper.readTree(same.get(0)).path("data").path("id").longValue();
        call(a, get(C)).andExpect(jsonPath("$.data.total").value(1));
        call(b, delete(C + "/" + id)).andExpect(status().isOk());
        call(a, get(C)).andExpect(jsonPath("$.data.items[0].id").value(id));
        call(a, delete(C + "/" + id)).andExpect(status().isOk());
        call(a, delete(C + "/" + id)).andExpect(status().isOk());
        call(a, get(C)).andExpect(jsonPath("$.data.total").value(0));
        for (String table : List.of("answer_record", "profile_sync_outbox", "training_plan", "learning_fact_revision")) {
            assertThat(db.queryForObject("SELECT COUNT(*) FROM " + table + " WHERE user_id=?", Long.class, a.getId())).isZero();
        }
    }

    @Test void optOutAndConcurrentVisitLeaveConsistentHistory() throws Exception {
        var a = user();
        call(a, json(put(P), "{\"enabled\":true}")).andExpect(status().isOk());
        var responses = race(() -> call(a, json(put(P), "{\"enabled\":false}")).andExpect(status().isOk()),
                () -> call(a, put(R + STORY)).andExpect(status().isOk()));
        boolean earlierVisit = mapper.readTree(responses.get(1)).path("data").path("recorded").booleanValue();
        call(a, get(P)).andExpect(jsonPath("$.data.enabled").value(false));
        call(a, put(R + LIVING)).andExpect(jsonPath("$.data.recorded").value(false));
        call(a, get(R)).andExpect(jsonPath("$.data.total").value(earlierVisit ? 1 : 0));
    }

    @Test void privateTimesAreStoredAndReturnedInUtcAcrossSessionZones() throws Exception {
        var account = user();
        var start = Instant.now().minusMillis(1);
        var plan = "{\"left\":\"shanghai\",\"right\":\"beijing\"}";
        call(account, put(F + STORY)).andExpect(status().isOk());
        call(account, json(put(P), "{\"enabled\":true}")).andExpect(status().isOk());
        call(account, put(R + STORY)).andExpect(status().isOk());
        call(account, json(post(C), plan)).andExpect(status().isOk());
        var end = Instant.now().plusMillis(1);
        var known = Instant.parse("2026-01-12T00:15:25.123456Z");
        for (var pair : List.of(List.of("personal_favorite", "updated_at"), List.of("personal_reading", "updated_at"),
                List.of("personal_compare", "saved_at"))) {
            String table = pair.get(0), column = pair.get(1);
            var stored = db.queryForObject("SELECT " + column + " FROM " + table + " WHERE user_id=?",
                    LocalDateTime.class, account.getId());
            assertThat(stored.toInstant(ZoneOffset.UTC)).as(table).isBetween(start, end);
            db.update("UPDATE " + table + " SET " + column + "=? WHERE user_id=?",
                    LocalDateTime.ofInstant(known, ZoneOffset.UTC), account.getId());
        }
        call(account, put(F + STORY)).andExpect(status().isOk());
        call(account, get(F)).andExpect(jsonPath("$.data.items[0].updatedAt").value(known.toString()));
        call(account, get(R)).andExpect(jsonPath("$.data.items[0].updatedAt").value(known.toString()));
        call(account, json(post(C), plan)).andExpect(jsonPath("$.data.savedAt").value(known.toString()));
        call(account, get(C)).andExpect(jsonPath("$.data.items[0].savedAt").value(known.toString()));
        call(account, put(R + STORY)).andExpect(status().isOk());
        String body = call(account, get(R)).andReturn().getResponse().getContentAsString();
        var revisit = Instant.parse(mapper.readTree(body).at("/data/items/0/updatedAt").textValue());
        assertThat(revisit).isBetween(start, Instant.now().plusMillis(1));
    }

    private List<String> race(Callable<ResultActions> first, Callable<ResultActions> second) throws Exception {
        var barrier = new CyclicBarrier(2);
        var workers = Executors.newFixedThreadPool(2);
        try {
            var results = workers.invokeAll(List.of(atBarrier(barrier, first), atBarrier(barrier, second)), 15, TimeUnit.SECONDS);
            return List.of(results.get(0).get(), results.get(1).get());
        } finally {
            workers.shutdownNow();
        }
    }

    private Callable<String> atBarrier(CyclicBarrier barrier, Callable<ResultActions> request) {
        return () -> {
            barrier.await(5, TimeUnit.SECONDS);
            return request.call().andReturn().getResponse().getContentAsString();
        };
    }
}

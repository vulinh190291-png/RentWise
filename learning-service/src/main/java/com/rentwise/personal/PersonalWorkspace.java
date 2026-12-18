package com.rentwise.personal;

import com.rentwise.common.exception.DomainException;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

import static java.time.ZoneOffset.UTC;

@Service
@Transactional(readOnly = true)
public class PersonalWorkspace {
    enum Articles {
        FAVORITES("personal_favorite"), READING("personal_reading");
        final String table;
        Articles(String table) { this.table = table; }
    }

    record Page<T>(List<T> items, int page, int size, long total) {}
    record Article(String type, String contentId, Instant updatedAt) {}
    record Comparison(long id, String left, String right, Instant savedAt) {}

    // V004 DATETIME(6) stores UTC wall time. Bind and read LocalDateTime to keep JDBC
    // and database session time zones out of the conversion to the API's Instant.
    private static final RowMapper<Comparison> COMPARISON = (rs, i) -> new Comparison(
            rs.getLong("id"), rs.getString("left_slug"), rs.getString("right_slug"),
            rs.getObject("saved_at", LocalDateTime.class).toInstant(UTC));

    private final JdbcTemplate db;
    private final PersonalCatalog catalog;

    PersonalWorkspace(JdbcTemplate db, PersonalCatalog catalog) {
        this.db = db;
        this.catalog = catalog;
    }

    // Lock an existing row even for the user's first write. Preference changes and visits
    // share this lock, so a visit cannot commit after opt-out using an earlier preference.
    private void lockUser(long user) {
        if (db.queryForList("SELECT id FROM users WHERE id=? FOR UPDATE", Long.class, user).isEmpty()) {
            throw new DomainException(HttpStatus.UNAUTHORIZED, "Authentication required");
        }
    }

    public Page<Article> articles(long user, Articles articles, String type, int page, int size) {
        String where = " FROM " + articles.table + " WHERE user_id=?";
        List<Object> args = new ArrayList<>();
        args.add(user);
        if (type != null) {
            PersonalCatalog.checkType(type);
            where += " AND content_type=?";
            args.add(type);
        }
        long total = db.queryForObject("SELECT COUNT(*)" + where, Long.class, args.toArray());
        args.add(size);
        args.add(page * size);
        List<Article> rows = db.query("SELECT content_type,content_id,updated_at" + where
                        + " ORDER BY updated_at DESC,id DESC LIMIT ? OFFSET ?",
                (rs, i) -> new Article(rs.getString("content_type"), rs.getString("content_id"),
                        rs.getObject("updated_at", LocalDateTime.class).toInstant(UTC)), args.toArray());
        return new Page<>(rows, page, size, total);
    }

    private boolean contains(long user, Articles articles, String type, String id) {
        return db.queryForObject("SELECT COUNT(*) FROM " + articles.table
                + " WHERE user_id=? AND content_type=? AND content_id=?", Long.class, user, type, id) != 0;
    }

    public boolean favorite(long user, String type, String id) {
        catalog.requireArticle(type, id);
        return contains(user, Articles.FAVORITES, type, id);
    }

    @Transactional
    public void saveFavorite(long user, String type, String id) {
        catalog.requireArticle(type, id);
        lockUser(user);
        if (!contains(user, Articles.FAVORITES, type, id)) {
            db.update("INSERT INTO personal_favorite(user_id,content_type,content_id,updated_at) VALUES (?,?,?,?)",
                    user, type, id, LocalDateTime.now(UTC));
        }
    }

    @Transactional
    public void removeArticle(long user, Articles articles, String type, String id) {
        PersonalCatalog.checkType(type);
        PersonalCatalog.checkSlug(id); // Users can remove their records after an article is retired.
        lockUser(user);
        db.update("DELETE FROM " + articles.table + " WHERE user_id=? AND content_type=? AND content_id=?",
                user, type, id);
    }

    public boolean readingEnabled(long user) {
        return db.queryForObject("SELECT COUNT(*) FROM personal_preference WHERE user_id=? AND enabled=TRUE",
                Long.class, user) != 0;
    }

    @Transactional
    public void setReadingEnabled(long user, boolean enabled) {
        lockUser(user);
        db.update("INSERT INTO personal_preference(user_id,enabled) VALUES (?,?) ON DUPLICATE KEY UPDATE enabled=?",
                user, enabled, enabled);
    }

    @Transactional
    public boolean recordReading(long user, String type, String id) {
        catalog.requireArticle(type, id);
        lockUser(user);
        if (!readingEnabled(user)) return false;
        var visitTime = LocalDateTime.now(UTC);
        db.update("INSERT INTO personal_reading(user_id,content_type,content_id,updated_at) VALUES (?,?,?,?) "
                        + "ON DUPLICATE KEY UPDATE updated_at=?", user, type, id, visitTime, visitTime);
        return true;
    }

    @Transactional
    public void clearReading(long user) {
        lockUser(user);
        db.update("DELETE FROM personal_reading WHERE user_id=?", user);
    }

    public Page<Comparison> comparisons(long user, int page, int size) {
        long total = db.queryForObject("SELECT COUNT(*) FROM personal_compare WHERE user_id=?", Long.class, user);
        var rows = db.query("SELECT id,left_slug,right_slug,saved_at FROM personal_compare WHERE user_id=? "
                + "ORDER BY saved_at DESC,id DESC LIMIT ? OFFSET ?", COMPARISON, user, size, page * size);
        return new Page<>(rows, page, size, total);
    }

    @Transactional
    public Comparison saveComparison(long user, String left, String right) {
        catalog.requirePair(left, right);
        String key = left.compareTo(right) < 0 ? left + ":" + right : right + ":" + left;
        lockUser(user);
        // A retry in the reverse direction keeps both the original order and save time.
        String select = "SELECT id,left_slug,right_slug,saved_at FROM personal_compare WHERE user_id=? AND pair_key=?";
        var existing = db.query(select, COMPARISON, user, key);
        if (!existing.isEmpty()) return existing.get(0);
        db.update("INSERT INTO personal_compare(user_id,left_slug,right_slug,pair_key,saved_at) VALUES (?,?,?,?,?)",
                user, left, right, key, LocalDateTime.now(UTC));
        return db.queryForObject(select, COMPARISON, user, key);
    }

    @Transactional
    public void removeComparison(long user, long id) {
        if (id <= 0) throw PersonalCatalog.invalid();
        lockUser(user);
        db.update("DELETE FROM personal_compare WHERE user_id=? AND id=?", user, id);
    }
}

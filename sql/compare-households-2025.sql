-- MySQL 8.0.16+. Run as one batch on a fresh connection, without --force.
-- Select rentwise_content_v04 or an isolated rentwise_content_test_* schema first.
-- Named CHECK failures abort the batch; disconnect rolls back the transaction.
SET NAMES utf8mb4;
CREATE TEMPORARY TABLE import_check (
    content_db BOOLEAN CONSTRAINT ck_import_content_db CHECK (content_db = 1),
    innodb_tables BOOLEAN CONSTRAINT ck_import_innodb_tables CHECK (innodb_tables = 1),
    expected_metrics BOOLEAN CONSTRAINT ck_import_expected_metrics CHECK (expected_metrics = 1),
    three_cities BOOLEAN CONSTRAINT ck_import_three_cities CHECK (three_cities = 1),
    safe_relabel BOOLEAN CONSTRAINT ck_import_safe_relabel CHECK (safe_relabel = 1),
    matching_sources BOOLEAN CONSTRAINT ck_import_matching_sources CHECK (matching_sources = 1),
    matching_values BOOLEAN CONSTRAINT ck_import_matching_values CHECK (matching_values = 1)
);
INSERT INTO import_check(content_db)
SELECT COALESCE(DATABASE() = 'rentwise_content_v04' OR DATABASE() REGEXP '^rentwise_content_test_[a-z0-9_]+$', FALSE);

CREATE TEMPORARY TABLE household_2025 (
    slug VARCHAR(64) PRIMARY KEY, source_id BIGINT UNIQUE, title VARCHAR(255), url VARCHAR(1000),
    consumption INT, disposable_income INT
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
INSERT INTO household_2025 VALUES
('beijing', 202501, '北京市2025年国民经济和社会发展统计公报',
 'https://tjj.beijing.gov.cn/tjsj_31433/tjgb_31445/ndgb_31446/202603/t20260326_4566469.html', 50667, 89090),
('shanghai', 202502, '2025年上海市国民经济和社会发展统计公报',
 'https://tjj.sh.gov.cn/tjgb/20260330/e0772941e8e041eaaad2df850b44ef98.html', 54765, 91987),
('suzhou', 202503, '2025年苏州市国民经济和社会发展统计公报',
 'https://tjj.suzhou.gov.cn/sztjj/tjgb/202604/3dc4b574cabd4e86b36ec5d3280e927c.shtml', 50196, 80796);
CREATE TEMPORARY TABLE expected_value (
    city_id BIGINT, metric_id BIGINT, source_id BIGINT, amount INT,
    PRIMARY KEY(city_id,metric_id)
);
SET @period = '2025全年', @unit = '元/人·年', @scope = '全市常住居民（城乡合计）',
    @method = '住户收支与生活状况调查，年度人均金额', @checked = '2026-12-06';

SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
START TRANSACTION;
INSERT INTO import_check(innodb_tables)
SELECT COUNT(*) = 4 FROM information_schema.tables WHERE table_schema = DATABASE()
    AND table_name IN ('city','metric','source','city_metric_value') AND engine = 'InnoDB';
SELECT id,code,name,dimension,kind FROM metric WHERE id IN (3,5);
INSERT INTO import_check(expected_metrics)
SELECT COUNT(*) = 2 FROM metric WHERE kind = 'NUMBER' AND dimension = code AND
    ((id = 3 AND code = 'cost' AND name IN ('居住成本','全体居民人均消费支出'))
     OR (id = 5 AND code = 'employment' AND name IN ('就业发展','全体居民人均可支配收入')));
INSERT INTO expected_value
SELECT c.id,m.id,h.source_id,IF(m.id = 3,h.consumption,h.disposable_income)
FROM household_2025 h JOIN city c ON c.slug=h.slug CROSS JOIN metric m WHERE m.id IN (3,5);
INSERT INTO import_check(three_cities) SELECT COUNT(*) = 6 FROM expected_value;
SELECT c.slug,m.code,v.numeric_value,v.text_value,v.period,v.unit,v.scope,v.method,v.source_id
FROM expected_value e JOIN city c ON c.id=e.city_id JOIN metric m ON m.id=e.metric_id
LEFT JOIN city_metric_value v ON v.city_id=e.city_id AND v.metric_id=e.metric_id ORDER BY c.slug,m.id;

-- Refuse to redefine any pre-existing observations outside this reviewed batch.
INSERT INTO import_check(safe_relabel)
SELECT NOT EXISTS (SELECT 1 FROM city_metric_value v JOIN metric m ON m.id=v.metric_id
    LEFT JOIN expected_value e ON e.city_id=v.city_id AND e.metric_id=v.metric_id
    WHERE m.id IN (3,5) AND m.name IN ('居住成本','就业发展') AND e.city_id IS NULL);
INSERT INTO import_check(matching_sources)
SELECT NOT EXISTS (SELECT 1 FROM household_2025 h JOIN source s ON h.source_id=s.id
    WHERE BINARY s.title <> BINARY h.title OR BINARY s.url <> BINARY h.url OR s.checked_at <> @checked);
INSERT INTO import_check(matching_values)
SELECT NOT EXISTS (SELECT 1 FROM expected_value e JOIN city_metric_value v
    ON v.city_id=e.city_id AND v.metric_id=e.metric_id WHERE
    NOT(v.numeric_value <=> e.amount) OR v.text_value IS NOT NULL OR v.source_id <> e.source_id
    OR BINARY v.period <> BINARY @period OR BINARY v.unit <> BINARY @unit
    OR BINARY v.scope <> BINARY @scope OR BINARY v.method <> BINARY @method);

UPDATE metric SET name='全体居民人均消费支出' WHERE id=3 AND name='居住成本';
UPDATE metric SET name='全体居民人均可支配收入' WHERE id=5 AND name='就业发展';
INSERT INTO source(id,title,url,checked_at)
SELECT h.source_id,h.title,h.url,@checked FROM household_2025 h
WHERE NOT EXISTS (SELECT 1 FROM source s WHERE s.id=h.source_id);
INSERT INTO city_metric_value(id,city_id,metric_id,source_id,numeric_value,period,unit,scope,method)
SELECT e.source_id*10+e.metric_id,e.city_id,e.metric_id,e.source_id,e.amount,@period,@unit,@scope,@method
FROM expected_value e WHERE NOT EXISTS (SELECT 1 FROM city_metric_value v
    WHERE v.city_id=e.city_id AND v.metric_id=e.metric_id);
COMMIT;
SELECT c.slug,m.name,v.numeric_value,v.period,v.unit,v.scope,v.method,s.title,s.url,s.checked_at
FROM expected_value e JOIN city_metric_value v ON v.city_id=e.city_id AND v.metric_id=e.metric_id
JOIN city c ON c.id=v.city_id JOIN metric m ON m.id=v.metric_id JOIN source s ON s.id=v.source_id
ORDER BY c.slug,m.id;

package com.rentwise.gateway;

import com.alibaba.nacos.api.NacosFactory;
import com.alibaba.nacos.api.config.ConfigService;
import com.alibaba.nacos.api.config.listener.AbstractListener;
import com.alibaba.nacos.api.exception.NacosException;
import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

import java.util.Properties;

@Component
@ConditionalOnProperty(name = "rentwise.config.enabled", havingValue = "true")
final class DirectoryConfigSubscription extends AbstractListener {
    static final String DATA_ID = "city-directory-cache-seconds";
    private static final Logger LOG = LoggerFactory.getLogger(DirectoryConfigSubscription.class);
    private final CityDirectoryCache cache;
    private final Properties connection = new Properties();
    private final String group;
    private ConfigService client;

    DirectoryConfigSubscription(CityDirectoryCache cache,
            @Value("${spring.cloud.nacos.discovery.server-addr}") String address,
            @Value("${spring.cloud.nacos.discovery.namespace}") String namespace,
            @Value("${rentwise.config.group}") String group,
            @Value("${rentwise.config.username:}") String username,
            @Value("${rentwise.config.password:}") String password) {
        this.cache = cache;
        this.group = group;
        connection.setProperty("serverAddr", address);
        connection.setProperty("namespace", namespace);
        connection.setProperty("username", username);
        connection.setProperty("password", password);
    }

    @PostConstruct
    synchronized void start() throws NacosException {
        client = NacosFactory.createConfigService(connection);
        try {
            cache.apply(client.getConfigAndSignListener(DATA_ID, group, 5000, this));
        } catch (RuntimeException | NacosException ex) {
            client.shutDown();
            throw ex;
        }
    }

    @Override
    public synchronized void receiveConfigInfo(String config) {
        try {
            cache.apply(config);
        } catch (IllegalArgumentException ex) {
            LOG.warn("Rejected invalid city directory cache duration; retaining previous value");
        }
    }

    @PreDestroy
    void close() throws NacosException {
        client.removeListener(DATA_ID, group, this);
        client.shutDown();
    }
}

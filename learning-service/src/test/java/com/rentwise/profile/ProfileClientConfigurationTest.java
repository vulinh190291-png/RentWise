package com.rentwise.profile;

import com.rentwise.common.exception.DomainException;
import com.rentwise.profile.service.ProfileClientConfiguration;
import com.rentwise.profile.service.RemoteProfileFacade;
import com.rentwise.training.service.TrainingSnapshotService;
import java.net.ServerSocket;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import org.junit.jupiter.api.Test;
import org.springframework.boot.autoconfigure.AutoConfigurations;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;
import org.springframework.cloud.client.discovery.simple.SimpleDiscoveryClientAutoConfiguration;
import org.springframework.cloud.client.loadbalancer.LoadBalancerAutoConfiguration;
import org.springframework.cloud.loadbalancer.config.BlockingLoadBalancerClientAutoConfiguration;
import org.springframework.http.HttpStatus;
import org.springframework.web.client.RestClient;

import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

/** Real Spring LoadBalancer + local HTTP fixtures; no Nacos/MySQL claim. */
class ProfileClientConfigurationTest {
    private final ApplicationContextRunner runner = new ApplicationContextRunner()
            .withConfiguration(AutoConfigurations.of(
                    org.springframework.cloud.commons.util.UtilAutoConfiguration.class,
                    SimpleDiscoveryClientAutoConfiguration.class,
                    LoadBalancerAutoConfiguration.class,
                    org.springframework.cloud.loadbalancer.config.LoadBalancerAutoConfiguration.class,
                    BlockingLoadBalancerClientAutoConfiguration.class))
            .withUserConfiguration(ProfileClientConfiguration.class)
            .withPropertyValues("rentwise.profile.remote-enabled=true", "rentwise.internal-key=test-only-key",
                    "spring.cloud.loadbalancer.retry.enabled=false", "spring.cloud.loadbalancer.cache.enabled=false");

    private RemoteProfileFacade facade(org.springframework.context.ApplicationContext context) {
        var snapshot = mock(TrainingSnapshotService.class);
        when(snapshot.build(42L)).thenReturn(new TrainingSnapshotService.ProfileSnapshot(1, List.of(), List.of()));
        return new RemoteProfileFacade(snapshot, context.getBean("profileRestClient", RestClient.class), java.util.Optional.empty());
    }

    @Test
    void discoverySelectsBothInstancesAndPreservesSyncRequest() throws Exception {
        try (var first = new Endpoint(0); var second = new Endpoint(0)) {
            runner.withPropertyValues("rentwise.profile.mode=discovery",
                    "spring.cloud.discovery.client.simple.instances.profile-service[0].uri=" + first.url(),
                    "spring.cloud.discovery.client.simple.instances.profile-service[1].uri=" + second.url())
                    .run(context -> {
                        assertThat(context).hasNotFailed();
                        var facade = facade(context);
                        for (int i = 0; i < 4; i++) assertThat(facade.getProfile(42L).topics()).hasSize(5);
                        assertThat(first.calls.get()).isEqualTo(2);
                        assertThat(second.calls.get()).isEqualTo(2);
                        assertThat(facade.initializeFromDiagnosis(42L).userId()).isEqualTo(42L);
                        assertThat(first.posts.get() + second.posts.get()).isEqualTo(1);
                        assertThat(first.badKeys.get() + second.badKeys.get()).isZero();
                    });
        }
    }

    @Test
    void fixedModeUsesLiteralAddressWithoutDiscovery() throws Exception {
        try (var endpoint = new Endpoint(0)) {
            runner.withPropertyValues("rentwise.profile.base-url=" + endpoint.url())
                    .run(context -> {
                        assertThat(context).hasNotFailed();
                        assertThat(context).doesNotHaveBean("profileDiscoveryBuilder");
                        assertThat(facade(context).getProfile(42L).userId()).isEqualTo(42L);
                        assertThat(endpoint.calls.get()).isEqualTo(1);
                        assertThat(endpoint.badKeys.get()).isZero();
                    });
        }
    }

    @Test
    void missingInstanceIs502AndNeverFallsBackToFixedUrl() throws Exception {
        try (var endpoint = new Endpoint(0)) {
            runner.withPropertyValues("rentwise.profile.mode=discovery", "rentwise.profile.base-url=" + endpoint.url())
                    .run(context -> {
                        assertThat(context).hasNotFailed();
                        assertStatus(() -> facade(context).getProfile(42L), HttpStatus.BAD_GATEWAY);
                        assertThat(endpoint.calls.get()).isZero();
                    });
        }
    }

    @Test
    void slowHttpResponseTimesOutWithoutRetry() throws Exception {
        try (var endpoint = new Endpoint(1000)) {
            runner.withPropertyValues("rentwise.profile.base-url=" + endpoint.url(),
                    "rentwise.profile.connect-timeout-ms=200", "rentwise.profile.read-timeout-ms=100")
                    .run(context -> {
                        assertStatus(() -> facade(context).initializeFromDiagnosis(42L), HttpStatus.GATEWAY_TIMEOUT);
                        assertThat(endpoint.calls.get()).isEqualTo(1);
                    });
        }
    }

    @Test
    void refusedConnectionIs502() throws Exception {
        String address;
        try (var endpoint = new Endpoint(0)) { address = endpoint.url(); }
        runner.withPropertyValues("rentwise.profile.base-url=" + address)
                .run(context -> assertStatus(() -> facade(context).getProfile(42L), HttpStatus.BAD_GATEWAY));
    }

    @Test
    void redirectNeverForwardsInternalKeyToAnotherOrigin() throws Exception {
        try (var source = new Endpoint(0); var target = new Endpoint(0)) {
            source.redirect = target.url() + "/internal/profiles/42";
            runner.withPropertyValues("rentwise.profile.base-url=" + source.url())
                    .run(context -> {
                        assertStatus(() -> facade(context).getProfile(42L), HttpStatus.BAD_GATEWAY);
                        assertThat(source.calls.get()).isEqualTo(1);
                        assertThat(target.calls.get()).isZero();
                    });
        }
    }

    @Test
    void invalidConfigurationFailsAtStartup() {
        for (String property : List.of("rentwise.profile.mode=typo", "rentwise.profile.read-timeout-ms=0",
                "rentwise.profile.connect-timeout-ms=-1", "rentwise.profile.base-url=file:///tmp/profile")) {
            runner.withPropertyValues(property).run(context -> {
                assertThat(context).hasFailed();
                assertThat(context.getStartupFailure()).hasRootCauseInstanceOf(IllegalArgumentException.class);
            });
        }
    }

    private void assertStatus(org.assertj.core.api.ThrowableAssert.ThrowingCallable call, HttpStatus status) {
        assertThatThrownBy(call).isInstanceOfSatisfying(DomainException.class,
                ex -> assertThat(ex.status()).isEqualTo(status));
    }

    private static class Endpoint implements AutoCloseable {
        final ServerSocket server;
        final java.util.concurrent.ExecutorService executor = Executors.newCachedThreadPool();
        final AtomicInteger calls = new AtomicInteger();
        final AtomicInteger posts = new AtomicInteger();
        final AtomicInteger badKeys = new AtomicInteger();
        volatile String redirect;
        Endpoint(long delay) throws Exception {
            // Blocking sockets avoid the host JDK Selector/Pipe loopback failure.
            server = new ServerSocket();
            server.bind(new InetSocketAddress("127.0.0.1", 0));
            executor.submit(() -> {
                while (!server.isClosed()) {
                    try {
                        var socket = server.accept();
                        executor.submit(() -> {
                            try (socket) {
                                var input = new BufferedReader(new InputStreamReader(socket.getInputStream(), StandardCharsets.UTF_8));
                                String request = input.readLine();
                                boolean validKey = false;
                                int length = 0;
                                boolean chunked = false;
                                for (String line; (line = input.readLine()) != null && !line.isEmpty();) {
                                    if (line.equalsIgnoreCase("X-Internal-Key: test-only-key")) validKey = true;
                                    if (line.toLowerCase(java.util.Locale.ROOT).startsWith("content-length:")) length = Integer.parseInt(line.substring(15).trim());
                                    if (line.equalsIgnoreCase("Transfer-Encoding: chunked")) chunked = true;
                                }
                                var requestBody = new StringBuilder();
                                if (chunked) {
                                    for (int size; (size = Integer.parseInt(input.readLine(), 16)) > 0;) {
                                        requestBody.append(readBody(input, size));
                                        input.readLine();
                                    }
                                    input.readLine();
                                } else requestBody.append(readBody(input, length));
                                calls.incrementAndGet();
                                if (!validKey) badKeys.incrementAndGet();
                                if (redirect != null) {
                                    socket.getOutputStream().write(("HTTP/1.1 302 Found\r\nLocation: " + redirect
                                            + "\r\nContent-Length: 0\r\nConnection: close\r\n\r\n").getBytes(StandardCharsets.US_ASCII));
                                    return;
                                }
                                if (request.startsWith("POST /internal/profiles/42/sync ") && requestBody.toString().contains("snapshotVersion")) posts.incrementAndGet();
                                Thread.sleep(delay);
                                String topics = String.join(",", List.of("DEPOSIT_RETURN", "EARLY_TERMINATION", "REPAIR_RESPONSIBILITY", "COST_BEARING", "BREACH_LIABILITY")
                                        .stream().map(t -> "{\"topic\":\"" + t + "\",\"masteryScore\":60}").toList());
                                byte[] body = ("{\"userId\":42,\"snapshotVersion\":1,\"topics\":[" + topics + "]}").getBytes(StandardCharsets.UTF_8);
                                var output = socket.getOutputStream();
                                output.write(("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: " + body.length + "\r\nConnection: close\r\n\r\n").getBytes(StandardCharsets.US_ASCII));
                                output.write(body);
                            } catch (InterruptedException ex) { Thread.currentThread().interrupt(); }
                            catch (java.io.IOException ex) { /* Client timeout closes its socket. Assertions detect missing responses. */ }
                        });
                    } catch (java.io.IOException ex) { if (!server.isClosed()) throw new RuntimeException(ex); }
                }
            });
        }
        String url() { return "http://127.0.0.1:" + server.getLocalPort(); }
        private String readBody(BufferedReader input, int length) throws java.io.IOException {
            char[] body = new char[length];
            int read = 0;
            while (read < length) { int n = input.read(body, read, length-read); if (n < 0) break; read += n; }
            return new String(body, 0, read);
        }
        public void close() throws Exception { server.close(); executor.shutdownNow(); }
    }
}

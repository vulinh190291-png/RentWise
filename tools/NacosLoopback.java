import com.alibaba.nacos.bootstrap.NacosBootstrap;
import io.grpc.ServerBuilder;
import io.grpc.ServerProvider;
import io.grpc.ServerRegistry;
import io.grpc.netty.shaded.io.grpc.netty.NettyServerBuilder;

import java.net.InetSocketAddress;
import java.nio.channels.Selector;

/** Isolated Nacos 3.0.3 process only. JRaft 1.3.14 calls ServerBuilder.forPort(int)
 * without reading nacos.remote.grpc.listen.ip. Use gRPC's process-local provider API
 * to bind that server to IPv4 loopback before starting the original Nacos main. */
public final class NacosLoopback extends ServerProvider {
    @Override protected boolean isAvailable() { return true; }
    @Override protected int priority() { return 10; }
    @Override protected ServerBuilder<?> builderForPort(int port) {
        if (port != Integer.getInteger("nacos.server.main.port") - 1000) {
            throw new IllegalStateException("Unexpected JRaft port");
        }
        return NettyServerBuilder.forAddress(new InetSocketAddress("127.0.0.1", port));
    }

    public static void main(String[] args) throws java.io.IOException {
        NacosLoopback local = new NacosLoopback();
        ServerRegistry.getDefaultRegistry().register(local);
        if (ServerProvider.provider() != local || !"127.0.0.1".equals(System.getProperty("server.address"))
                || !"127.0.0.1".equals(System.getProperty("nacos.remote.grpc.listen.ip"))
                || !"server".equals(System.getProperty("nacos.deployment.type"))
                || !Boolean.getBoolean("nacos.standalone")) {
            throw new IllegalStateException("Loopback preflight failed");
        }
        if (args.length == 1 && "--check".equals(args[0])) {
            // Reproduce the Windows JDK 17 selector boundary without starting any server.
            try (Selector ignored = Selector.open()) { return; }
        }
        if (args.length != 0) throw new IllegalArgumentException("Unexpected launch arguments");
        ProcessHandle parent = ProcessHandle.current().parent().orElseThrow();
        parent.onExit().thenRun(() -> System.exit(1));
        NacosBootstrap.main(new String[0]);
    }
}

import java.security.MessageDigest;
import java.util.HexFormat;

/** Fail closed if the official launcher cannot find our loopback-only bootstrap first. */
public final class LocalServer {
    public static void main(String[] args) throws Exception {
        ClassLoader loader = Thread.currentThread().getContextClassLoader();
        Class<?> bootstrap = Class.forName("org.apache.seata.core.rpc.netty.NettyServerBootstrap", false, loader);
        try (var stream = bootstrap.getResourceAsStream("NettyServerBootstrap.class")) {
            var hash = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(stream.readAllBytes()));
            if (!hash.equals(System.getProperty("rw.bootstrap.digest"))) {
                throw new IllegalStateException("Restricted Seata listener missing");
            }
        }
        System.out.println("RentWise loopback guard verified");
        Class.forName("org.apache.seata.server.ServerApplication", true, loader)
                .getMethod("main", String[].class).invoke(null, (Object) args);
    }
}

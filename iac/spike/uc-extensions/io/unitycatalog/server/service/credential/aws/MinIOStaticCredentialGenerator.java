package io.unitycatalog.server.service.credential.aws;

import io.unitycatalog.server.service.credential.CredentialContext;
import java.time.Instant;
import software.amazon.awssdk.services.sts.model.Credentials;

/**
 * Spike credential generator for an S3-compatible object store (Silo/MinIO)
 * reached with static keys and NO session token: MinIO-compatible stores
 * reject arbitrary session tokens, so the static per-bucket generator (which
 * passes the configured dummy token through) yields 403s.
 *
 * <p>Credentials come from the container environment (LAKEHOUSE_ROOT_USER /
 * LAKEHOUSE_ROOT_PASSWORD), set by docker-compose. Vended for one hour.
 */
public class MinIOStaticCredentialGenerator implements AwsCredentialGenerator {

  @Override
  public Credentials generate(CredentialContext ctx) {
    long expiresAt = System.currentTimeMillis() + 3600_000L;
    return Credentials.builder()
        .accessKeyId(System.getenv("LAKEHOUSE_ROOT_USER"))
        .secretAccessKey(System.getenv("LAKEHOUSE_ROOT_PASSWORD"))
        // Empty (not null): FileOperationsImpl.getS3Config does Map.copyOf(config),
        // which NPEs on null values, while MinIO-compatible stores reject a real
        // dummy session token. The SDK treats an empty token as absent.
        .sessionToken("")
        .expiration(Instant.ofEpochMilli(expiresAt))
        .build();
  }
}

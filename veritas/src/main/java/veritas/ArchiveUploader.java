package veritas;

import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;

public class ArchiveUploader {

    private static final HttpClient client = HttpClient.newHttpClient();

    public static String upload(Path pdf, Book book, String id) throws IOException {
        // read the keys from the terminal, never from the code
        String access = System.getenv("IA_ACCESS");
        String secret = System.getenv("IA_SECRET");
        if (access == null || secret == null) {
            throw new IOException("Set IA_ACCESS and IA_SECRET first");
        }
        String collection = System.getenv().getOrDefault("IA_COLLECTION", "opensource");

        // stop if someone already uses this item name
        HttpRequest check = HttpRequest.newBuilder(URI.create("https://archive.org/metadata/" + id)).build();
        if (!send(check).body().trim().equals("{}")) {
            throw new IOException("This id is already taken on archive.org: " + id);
        }

        // build the upload request
        String fileName = id + ".pdf";
        HttpRequest request = HttpRequest.newBuilder(URI.create("https://s3.us.archive.org/" + id + "/" + fileName))
                .header("Authorization", "LOW " + access + ":" + secret)
                .header("x-archive-auto-make-bucket", "1")
                .header("x-archive-meta-mediatype", "texts")
                .header("x-archive-meta-collection", collection)
                .header("x-archive-meta-title", encode(book.title()))
                .header("x-archive-meta-creator", encode(book.author()))
                .PUT(HttpRequest.BodyPublishers.ofFile(pdf))
                .build();

        // send it, and try again if archive.org is busy (503)
        HttpResponse<String> response = send(request);
        for (int tries = 1; response.statusCode() == 503 && tries <= 3; tries++) {
            System.out.println("archive.org is busy, trying again in " + tries * 10 + " seconds...");
            sleep(tries * 10);
            response = send(request);
        }

        // anything outside 200-299 means it failed
        int code = response.statusCode();
        if (code < 200 || code >= 300) {
            throw new IOException("Upload failed (" + code + "): " + response.body());
        }
        return "https://archive.org/download/" + id + "/" + fileName;
    }

    // headers can't hold Tamil letters, so send them as uri(%E0%AE...)
    private static String encode(String text) {
        return "uri(" + URLEncoder.encode(text, StandardCharsets.UTF_8).replace("+", "%20") + ")";
    }

    private static HttpResponse<String> send(HttpRequest request) throws IOException {
        try {
            return client.send(request, HttpResponse.BodyHandlers.ofString());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IOException("Upload interrupted", e);
        }
    }

    private static void sleep(int seconds) throws IOException {
        try {
            Thread.sleep(seconds * 1000L);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IOException("Upload interrupted", e);
        }
    }
}
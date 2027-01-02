package veritas;

import java.io.*;
import java.net.http.*;
import java.nio.file.*;

import java.time.Duration;
import java.net.URI;

import org.apache.pdfbox.Loader;
import org.apache.pdfbox.pdmodel.PDDocument;

public class PdfFetcher {

    private static final HttpClient client = HttpClient.newBuilder()
        .version(HttpClient.Version.HTTP_2)
        .followRedirects(HttpClient.Redirect.NORMAL)
        .connectTimeout(Duration.ofSeconds(30))
        .build();

    private static Path URLHandler(String url) throws IOException{

        //Checking if the URL is well formed
        URI uri;
        try{
            uri = URI.create(url);
        }
        catch(IllegalArgumentException e){
            throw new IOException("Invalid URL: " + url, e);
        }

        HttpRequest request = HttpRequest.newBuilder()
            .uri(uri)
            .timeout(Duration.ofSeconds(30))
            .GET()
            .build();

        //Making the request and saving the response
        HttpResponse<InputStream> response;
        try{
            response = client.send(request,
                HttpResponse.BodyHandlers.ofInputStream());
        }
        catch(InterruptedException e){
            Thread.currentThread().interrupt();
            throw new IOException("Download interrupted", e);
        }

        //Downloading the pdf
        try(InputStream input = response.body()){

            int code = response.statusCode();
            if(code<200 || code>=300){
                throw new IOException("HTTP error: " + code);
            }

            //The download file, it's empty here
            //NOTE: The file is downloaded inside the device's temp folder, if it needs to be downloaded somewhere else we can specify the path
            Path output = Files.createTempFile("downloaded-", ".pdf");

            //Copy and validate; roll back the download if either step fails
            boolean success = false;
            try{
                Files.copy(input, output, StandardCopyOption.REPLACE_EXISTING);
                isPDF(output);
                success = true;
                return output;
            }
            finally{
                if(!success){
                    Files.deleteIfExists(output);
                }
            }
        }
    }

    private static Path localHandler(String filePath) throws IOException{
        Path path = Path.of(filePath);

        //Validating path
        if(!Files.exists(path)){
            throw new FileNotFoundException("File does not exist: " + path);
        }

        //Checking whether it's a file and not a something like a directory
        if(!Files.isRegularFile(path)){
            throw new IOException("Provided file is not regular: " + path);
        }

        //No rollback here: this is the user's own file, so we only reject it
        isPDF(path);

        return path;
    }

    private static void isPDF(Path filePath) throws IOException{
        //loadPDF throws an IOException if the file can't be parsed as a PDF
        try(PDDocument pdf = Loader.loadPDF(filePath.toFile())){
            if(pdf.getNumberOfPages()<1){
                throw new IOException("Given PDF is empty");
            }
        }
    }

    public static Path getPdf(String pathOrUrl) throws IOException {
        if(pathOrUrl.startsWith("http://") || pathOrUrl.startsWith("https://")){
            return URLHandler(pathOrUrl);
        }
        return localHandler(pathOrUrl);
    }
}
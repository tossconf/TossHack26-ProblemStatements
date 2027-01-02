package veritas;

import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.Callable;

import picocli.CommandLine;
import picocli.CommandLine.Command;
import picocli.CommandLine.Option;
import picocli.CommandLine.Parameters;

@Command(name = "veritas", mixinStandardHelpOptions = true,
        description = "Uploads Tamil PDFs to archive.org and adds them to the Sanga Elakkiyam site.",
        subcommands = Main.Add.class)
public class Main {

    public static void main(String[] args) {
        System.exit(new CommandLine(new Main()).execute(args));   // picocli reads the args and runs the right command
    }

    @Command(name = "add", mixinStandardHelpOptions = true, description = "Upload a PDF and add it to the site.")
    static class Add implements Callable<Integer> {

        @Parameters(description = "PDF path or link") String input;
        @Option(names = "--site", required = true, description = "Website folder") Path site;
        @Option(names = "--title", required = true) String title;
        @Option(names = "--author", required = true) String author;
        @Option(names = "--level", required = true, description = "Category") String level;
        @Option(names = "--id", required = true, description = "archive.org item name") String id;
        @Option(names = "--url", description = "Link of a PDF already on archive.org (skips the upload)") String existingUrl;  
        @Option(names = "--dry-run", description = "Check everything, upload and change nothing") boolean dryRun;

        @Override
        public Integer call() throws Exception {              
            Path pdf = PdfFetcher.getPdf(input);
            Path cover = CoverMaker.makeCover(pdf, id);
            if (dryRun) {
                System.out.println("Dry run OK. Nothing uploaded or changed.");
                return 0;
            }
            String url = existingUrl != null ? existingUrl : ArchiveUploader.upload(pdf, book(""), id);   // 2. changed
            System.out.println("Link: " + url);              
            SiteUpdater.addBook(site, book(url), cover);
            System.out.println("Added to site: " + title);
            return 0;
        }

        private Book book(String url) {
            return new Book(title, author, "", level.trim().replace(' ', '_'), title,
                    url, "./img/" + id + ".jpg", List.of("core"));
        }
    }
}
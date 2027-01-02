package veritas;
import java.nio.file.Files;

import java.awt.image.BufferedImage;
import java.io.IOException;
import java.nio.file.Path;
import javax.imageio.ImageIO;

import org.apache.pdfbox.Loader;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.rendering.ImageType;
import org.apache.pdfbox.rendering.PDFRenderer;

public class CoverMaker {

    public static Path makeCover(Path pdf, String name) throws IOException {

        Path folder= Files.createTempDirectory("veritas-");
        Path output=folder.resolve(name+".jpg");

        try (PDDocument document = Loader.loadPDF(pdf.toFile())) {

            PDFRenderer renderer = new PDFRenderer(document);

            BufferedImage image = renderer.renderImageWithDPI(
                0, 120, ImageType.RGB
            );

            ImageIO.write(image, "jpg", output.toFile());
        }

        return output;
    }
}
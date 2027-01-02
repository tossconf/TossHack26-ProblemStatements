package veritas;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import com.fasterxml.jackson.databind.ObjectMapper;

public class SiteUpdater {

    public static void addBook(Path siteDir, Book book, Path cover) throws IOException {
        Path jsonFile=siteDir.resolve("issues.json");
        String json=Files.readString(jsonFile, StandardCharsets.UTF_8);
        ObjectMapper mapper=new ObjectMapper();
        if(json.contains(mapper.writeValueAsString(book.url()))){
            throw new IOException("Book already exists in the site : "+book.url());
        }
        String entry="{\n"+
        field(mapper, "title", book.title())+
        field(mapper, "author", book.author())+
        field(mapper, "authorUrl", book.authorUrl())+
        field(mapper, "level", book.level())+
        field(mapper, "info", book.info())+
        field(mapper, "url", book.url())+
        field(mapper, "cover", book.cover())+
        "\t\t\t\"tags\": [\n\t\t\t\t\"core\"\n\t\t\t]\n\t\t}";
        int before=mapper.readTree(json).get("books").size();
        String updated=insertBook(json, entry);
        int after=mapper.readTree(updated).get("books").size();
        if(after!=before+1){
            throw new IOException("Failed to add book to site, nothing was saved");
        }

        Files.copy(cover, siteDir.resolve("img").resolve(cover.getFileName()));
        Files.writeString(jsonFile, updated, StandardCharsets.UTF_8);
    }
    private static String field(ObjectMapper m, String key, String value) throws IOException {
    return "\t\t\t\"" + key + "\": " + m.writeValueAsString(value) + ",\n";
}
    static String insertBook(String json, String entry){
        int end = json.lastIndexOf(']');
        int last=json.lastIndexOf('}', end);
        return json.substring(0, last+1)+", "+entry+json.substring(last+1);
    }
}
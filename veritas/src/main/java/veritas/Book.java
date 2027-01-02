package veritas;

import java.util.List;

public record Book(
        String title,
        String author,
        String authorUrl,
        String level,
        String info,
        String url,
        String cover,
        List<String> tags) {
}
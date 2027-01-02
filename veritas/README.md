<img width="1511" height="903" alt="image" src="https://github.com/user-attachments/assets/93c7cc2d-6950-475d-9750-6b5acc54ddb6" /><img width="1511" height="903" alt="image" src="https://github.com/user-attachments/assets/fc3f061f-4211-40fb-a90e-e5129bd58da1" /># Veritas

A command-line tool that takes a Tamil PDF, uploads it to archive.org, and adds it to the [Sanga Elakkiyam](https://github.com/KaniyamFoundation/sangaelakkiyam-web) website, with its link and a cover image.

Built for TossHack26, [problem statement 10](https://github.com/tossconf/TossHack26-ProblemStatements/issues/10).

## How it works

1. Takes a PDF from your computer or a link, and checks it's a real PDF.
2. Makes a cover image from the first page.
3. Uploads the PDF to archive.org.
4. Adds the book to the site's `issues.json` and copies the cover into `img/`.

The issue mentions XML, but the site actually stores its books in `issues.json`, so that's what Veritas updates.

## Setup

Needs Java 17 or newer, and Maven.

```bash
git clone https://github.com/xRirv/Veritas.git
git clone https://github.com/KaniyamFoundation/sangaelakkiyam-web.git
cd Veritas
```

Get your archive.org keys from archive.org/account/s3.php, then:

```bash
export IA_ACCESS=your_access_key
export IA_SECRET=your_secret_key
```

## Usage

```bash
mvn compile exec:java -Dexec.mainClass=veritas.Main -Dexec.args="add book.pdf --site ../sangaelakkiyam-web --title 'Book title' --author 'Author' --level 'நற்றிணை' --id natrinai-1915"
```

Add `--dry-run` to check everything without uploading or changing anything.

## Screenshot

<img width="1511" height="903" alt="image" src="https://github.com/user-attachments/assets/28b69082-b531-4c81-bd34-830074bc21b1" />


## Team

- Aadithia: site updater, add command, upload
- Aravind: PDF input
- Caitlin: cover image

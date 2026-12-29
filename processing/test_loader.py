
from pathlib import Path
from processing.document_loader import load_document
from processing.text_cleaner import clean_text
from processing.chunker import chunk_document


DATA_FOLDER = Path("data/nimbus_sample_data/drive_upload")

success = 0
failed = 0

for file_path in DATA_FOLDER.rglob("*"):

    if not file_path.is_file():
        continue

    try:
        document = load_document(file_path, DATA_FOLDER)

        if document is None:
            continue

        document["text"] = clean_text(document["text"])

        chunks = chunk_document(document)

        print("\nSUCCESS:", document["file_name"])
        print("Characters:", len(document["text"]))
        print("Chunks:", len(chunks))

        success += 1

    except Exception as error:
        print("\nFAILED:", file_path.name)
        print("Reason:", error)
        failed += 1


print("\n========== SUMMARY ==========")
print("Successful:", success)
print("Failed:", failed)

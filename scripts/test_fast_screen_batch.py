#!/usr/bin/env python3
"""Regression checks for the fast routine-import screener."""
import json
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from fast_screen_batch import screen_batch
from reseller_descriptions import apply_reviewed_batch, digest


def write_image(path, text="", size=(640, 240), fill=(255, 255, 255)):
    image = Image.new("RGB", size, fill)
    if text:
        draw = ImageDraw.Draw(image)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 32)
        except OSError:
            font = ImageFont.load_default()
        draw.text((16, 90), text, fill=(0, 0, 0), font=font)
    image.save(path)
    return path


def qr_image(path, payload):
    try:
        import qrcode
    except Exception:
        import cv2

        encoder = cv2.QRCodeEncoder_create()
        matrix = encoder.encode(payload)
        image = Image.fromarray(matrix).convert("RGB").resize((320, 320), Image.NEAREST)
        image.save(path)
        return path
    qr = qrcode.QRCode(border=2, box_size=8)
    qr.add_data(payload)
    qr.make(fit=True)
    qr.make_image(fill_color="black", back_color="white").convert("RGB").save(path)
    return path


def inventory_row(**overrides):
    row = {
        "supplier_listing_id": "existing-1",
        "title": "Existing Glacier Account",
        "source_title": "Existing Glacier Account",
        "description": "Account level 70 with M416 Glacier.",
        "thumbnail": "",
        "gallery": [],
        "price": "99.00",
        "category": "Account",
    }
    row.update(overrides)
    return row


def candidate(**overrides):
    row = {
        "supplier_listing_id": "new-1",
        "url": "https://www.eldorado.gg/offer/new-1",
        "marketplace": "Eldorado",
        "title": "Fresh M416 Fool Account",
        "source_title": "Fresh M416 Fool Account",
        "description": "Account level 81 with M416 Fool Lv 7 and 40 mythics.",
        "original_description": "Account level 81 with M416 Fool Lv 7 and 40 mythics.",
        "price": "149.00",
        "category": "Account",
    }
    row.update(overrides)
    return row


def reasons_for(result, listing_id):
    for item in result["quarantine"]["items"]:
        if item["supplier_listing_id"] == listing_id:
            return item["reasons"]
    return []


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        existing_image = write_image(folder / "existing.webp", "INVENTORY SHOT")
        clean_image = write_image(folder / "clean.webp", "M416 FOOL LV7 MYTHICS")
        ocr_image = write_image(folder / "contact.webp", "WhatsApp +44 7700 900123")
        qr_path = qr_image(folder / "qr.webp", "https://t.me/ExampleSeller")

        inventory = [
            inventory_row(
                thumbnail=str(existing_image),
                gallery=[str(existing_image)],
                url="https://www.eldorado.gg/offer/existing-1",
            )
        ]

        clean = candidate(images=[str(clean_image)])
        duplicate_id = candidate(
            supplier_listing_id="existing-1",
            url="https://www.eldorado.gg/offer/other-id",
            title="Different Title",
            source_title="Different Title",
            description="Different body for duplicate id.",
            original_description="Different body for duplicate id.",
            images=[str(write_image(folder / "dup-id.webp", "DUP ID"))],
        )
        duplicate_title = candidate(
            supplier_listing_id="new-title",
            url="https://www.eldorado.gg/offer/new-title",
            title="Existing Glacier Account",
            source_title="Existing Glacier Account",
            description="Another unique description for title duplicate.",
            original_description="Another unique description for title duplicate.",
            images=[str(write_image(folder / "dup-title.webp", "DUP TITLE"))],
        )
        duplicate_description = candidate(
            supplier_listing_id="new-desc",
            url="https://www.eldorado.gg/offer/new-desc",
            title="Unique Title Desc Dup",
            source_title="Unique Title Desc Dup",
            description="Account level 70 with M416 Glacier.",
            original_description="Account level 70 with M416 Glacier.",
            images=[str(write_image(folder / "dup-desc.webp", "DUP DESC"))],
        )
        duplicate_url = candidate(
            supplier_listing_id="new-url",
            url="https://www.eldorado.gg/offer/existing-1",
            title="Unique Title URL Dup",
            source_title="Unique Title URL Dup",
            description="Unique description for URL duplicate.",
            original_description="Unique description for URL duplicate.",
            images=[str(write_image(folder / "dup-url.webp", "DUP URL"))],
        )
        duplicate_image = candidate(
            supplier_listing_id="new-image",
            url="https://www.eldorado.gg/offer/new-image",
            title="Unique Title Image Dup",
            source_title="Unique Title Image Dup",
            description="Unique description for image duplicate.",
            original_description="Unique description for image duplicate.",
            images=[str(existing_image)],
        )
        private_text = candidate(
            supplier_listing_id="new-contact",
            url="https://www.eldorado.gg/offer/new-contact",
            title="Contact Leak Title",
            source_title="Contact Leak Title",
            description="Account level 60. WhatsApp: +44 7700 900123",
            original_description="Account level 60. WhatsApp: +44 7700 900123",
            images=[str(write_image(folder / "text-contact.webp", "SAFE GAME TEXT"))],
        )
        ocr_contact = candidate(
            supplier_listing_id="new-ocr",
            url="https://www.eldorado.gg/offer/new-ocr",
            title="OCR Contact Title",
            source_title="OCR Contact Title",
            description="Account level 66 with unique OCR body.",
            original_description="Account level 66 with unique OCR body.",
            images=[str(ocr_image)],
        )
        qr_contact = candidate(
            supplier_listing_id="new-qr",
            url="https://www.eldorado.gg/offer/new-qr",
            title="QR Contact Title",
            source_title="QR Contact Title",
            description="Account level 67 with unique QR body.",
            original_description="Account level 67 with unique QR body.",
            images=[str(qr_path)],
        )
        official = candidate(
            supplier_listing_id="new-official",
            url="https://www.eldorado.gg/offer/new-official",
            title="Official Support Title",
            source_title="Official Support Title",
            description="Account level 72. Buy now on WhatsApp number +923454342911",
            original_description="Account level 72. Buy now on WhatsApp number +923454342911",
            images=[str(write_image(folder / "official.webp", "LEVEL 72 MYTHICS"))],
        )

        deduped = screen_batch(
            [clean, duplicate_id, duplicate_title, duplicate_description, duplicate_url],
            inventory,
            batch_dir=folder,
            dedupe_only=True,
            require_images=False,
        )
        assert {row["supplier_listing_id"] for row in deduped["clean"]["products"]} == {"new-1"}
        assert "duplicate supplier listing id" in reasons_for(deduped, "existing-1")
        assert "duplicate normalized title" in reasons_for(deduped, "new-title")
        assert "duplicate description hash" in reasons_for(deduped, "new-desc")
        assert "duplicate source URL" in reasons_for(deduped, "new-url")

        screened = screen_batch(
            [
                clean,
                duplicate_image,
                private_text,
                ocr_contact,
                qr_contact,
                official,
            ],
            inventory,
            batch_dir=folder,
            require_images=True,
            workers=2,
        )
        clean_ids = {row["supplier_listing_id"] for row in screened["clean"]["products"]}
        assert "new-1" in clean_ids
        assert "new-official" in clean_ids
        assert "duplicate image hash" in reasons_for(screened, "new-image")
        assert any("privacy" in reason for reason in reasons_for(screened, "new-contact"))
        ocr_reasons = reasons_for(screened, "new-ocr")
        assert ocr_reasons, "OCR contact image should be quarantined"
        assert any("privacy" in reason or "targeted image review" in reason for reason in ocr_reasons)
        qr_reasons = reasons_for(screened, "new-qr")
        assert any("QR code detected" in reason for reason in qr_reasons)

        products = screened["clean"]["products"]
        evidence = folder / "evidence.json"
        hashes = folder / "hashes.json"
        evidence.write_text(json.dumps(screened["clean"]["evidence"]), encoding="utf-8")
        hashes.write_text("{}", encoding="utf-8")
        apply_reviewed_batch(products, evidence, hashes)
        receipts = json.loads(hashes.read_text(encoding="utf-8"))
        for product in products:
            assert product["preserve_description"] is True
            assert product["title"] == product["source_title"]
            assert receipts[product["supplier_listing_id"]] == digest(product["description"])

        report_text = json.dumps(screened["quarantine"])
        assert "+44 7700 900123" not in report_text
        assert "t.me/ExampleSeller" not in report_text

    print("Fast batch screener dedupe, privacy, OCR/QR and apply_reviewed_batch checks passed")


if __name__ == "__main__":
    main()

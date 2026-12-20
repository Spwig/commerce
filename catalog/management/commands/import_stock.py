"""
Management command to import stock data from CSV

CSV Format:
    Product SKU, Warehouse Code, On Hand, [Variant SKU], [Low Stock Threshold]

Usage:
    ./manage.py import_stock --input stock_data.csv
    ./manage.py import_stock --input stock_data.csv --mode update (default)
    ./manage.py import_stock --input stock_data.csv --mode replace
    ./manage.py import_stock --input stock_data.csv --dry-run
"""

import csv

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Product, ProductVariant, StockItem, StockMovement, Warehouse
from core.spreadsheet_safety import restore_neutralised

User = get_user_model()


class Command(BaseCommand):
    help = "Import inventory stock data from CSV"

    def add_arguments(self, parser):
        parser.add_argument("--input", type=str, required=True, help="Input CSV file path")
        parser.add_argument(
            "--mode",
            type=str,
            choices=["update", "replace"],
            default="update",
            help="Import mode: update (add to existing) or replace (overwrite existing)",
        )
        parser.add_argument(
            "--dry-run", action="store_true", help="Preview changes without applying them"
        )
        parser.add_argument(
            "--create-missing",
            action="store_true",
            help="Create StockItems that don't exist (default: skip)",
        )

    def handle(self, *args, **options):
        input_file = options["input"]
        mode = options["mode"]
        dry_run = options["dry_run"]
        create_missing = options["create_missing"]

        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN MODE - No changes will be saved"))

        # Read CSV file
        try:
            with open(input_file, encoding="utf-8") as csvfile:
                reader = csv.DictReader(csvfile)

                # Validate CSV headers
                if not reader.fieldnames:
                    raise CommandError("CSV file is empty")
                required_fields = ["Product SKU", "Warehouse Code", "On Hand"]
                for field in required_fields:
                    if field not in reader.fieldnames:
                        raise CommandError(f"CSV missing required field: {field}")

                # The file is usually one export_stock wrote, which puts an apostrophe in
                # front of a SKU that would start a spreadsheet formula. Take it off again.
                rows = [
                    {key: restore_neutralised(value) for key, value in row.items()}
                    for row in reader
                ]

        except OSError as e:
            raise CommandError(f"Error reading file: {e}")

        # Process rows
        stats = {"created": 0, "updated": 0, "skipped": 0, "errors": 0}

        with transaction.atomic():
            for i, row in enumerate(rows, 1):
                try:
                    # Per-row savepoint so a database error on one row (e.g. a
                    # value out of range) doesn't poison the outer transaction
                    # and cascade failures onto every subsequent row.
                    with transaction.atomic():
                        result = self._process_row(row, mode, create_missing, dry_run)
                    stats[result] += 1

                except Exception as e:
                    stats["errors"] += 1
                    self.stdout.write(self.style.ERROR(f"Row {i}: Error - {str(e)}"))

            # Report results
            self.stdout.write("\n" + "=" * 50)
            self.stdout.write(self.style.SUCCESS("Import Summary:"))
            self.stdout.write(f"  Created: {stats['created']}")
            self.stdout.write(f"  Updated: {stats['updated']}")
            self.stdout.write(f"  Skipped: {stats['skipped']}")
            self.stdout.write(f"  Errors:  {stats['errors']}")

            if dry_run:
                self.stdout.write(self.style.WARNING("\nDRY RUN - Rolling back transaction"))
                raise CommandError("Dry run completed (transaction rolled back)")
            else:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"\n✓ Successfully imported {stats['created'] + stats['updated']} stock items"
                    )
                )

    @staticmethod
    def _parse_optional_int(value):
        """Return int for a supplied value (including "0"), or None when absent/blank."""
        if value is None or value.strip() == "":
            return None
        return int(value)

    def _process_row(self, row, mode, create_missing, dry_run):
        """
        Process a single CSV row.

        Returns:
            str: Result status ('created', 'updated', 'skipped')
        """
        sku = row["Product SKU"].strip()
        warehouse_code = row["Warehouse Code"].strip()
        on_hand = int(row["On Hand"])
        # Optional columns: distinguish an absent/blank cell (leave unchanged)
        # from a supplied value (apply it, including a valid 0).
        low_stock_threshold = self._parse_optional_int(row.get("Low Stock Threshold"))
        if low_stock_threshold is not None and low_stock_threshold < 0:
            raise ValueError(
                f'Low Stock Threshold for "{sku}" cannot be negative ({low_stock_threshold})'
            )
        variant_sku = (row.get("Variant SKU") or "").strip()

        # Validate product exists
        try:
            product = Product.objects.get(sku=sku)
        except Product.DoesNotExist:
            raise ValueError(f'Product with SKU "{sku}" not found')

        # Validate warehouse exists
        try:
            warehouse = Warehouse.objects.get(code=warehouse_code)
        except Warehouse.DoesNotExist:
            raise ValueError(f'Warehouse with code "{warehouse_code}" not found')

        # Resolve optional variant so products with variant-specific stock in a
        # single warehouse can be imported unambiguously.
        variant = None
        if variant_sku:
            try:
                variant = ProductVariant.objects.get(product=product, sku=variant_sku)
            except ProductVariant.DoesNotExist:
                raise ValueError(f'Variant with SKU "{variant_sku}" not found for product "{sku}"')

        # Check if StockItem exists. Lock the row with select_for_update() so the
        # read-modify-write below can't clobber a concurrent stock change.
        try:
            stock_item = StockItem.objects.select_for_update().get(
                product=product, warehouse=warehouse, variant=variant
            )
            existed = True
        except StockItem.DoesNotExist:
            if not create_missing:
                self.stdout.write(
                    self.style.WARNING(
                        f"  Skipped: {sku} @ {warehouse_code} (use --create-missing to create)"
                    )
                )
                return "skipped"
            stock_item = StockItem(product=product, warehouse=warehouse, variant=variant)
            existed = False

        # Store old values for stock movement
        old_on_hand = stock_item.on_hand if existed else 0

        # Compute the resulting on_hand and enforce the non-negative invariant
        # (save() does not run model validators).
        resulting_on_hand = on_hand if mode == "replace" else old_on_hand + on_hand
        if resulting_on_hand < 0:
            raise ValueError(
                f"Resulting on-hand quantity for {sku} @ {warehouse_code} "
                f"would be negative ({resulting_on_hand})"
            )

        # Apply only the fields this row intentionally changes.
        updated_fields = []
        if stock_item.on_hand != resulting_on_hand:
            stock_item.on_hand = resulting_on_hand
            updated_fields.append("on_hand")
        if (
            low_stock_threshold is not None
            and stock_item.low_stock_threshold != low_stock_threshold
        ):
            stock_item.low_stock_threshold = low_stock_threshold
            updated_fields.append("low_stock_threshold")

        # Save (unless dry run)
        if not dry_run:
            if existed:
                if updated_fields:
                    # Include updated_at so its auto_now timestamp refreshes;
                    # a partial save() only touches fields in update_fields.
                    stock_item.save(update_fields=updated_fields + ["updated_at"])
            else:
                stock_item.save()

            # Record stock movement if quantity changed
            if stock_item.on_hand != old_on_hand:
                StockMovement.objects.create(
                    stock_item=stock_item,
                    movement_type="adjustment",
                    quantity=stock_item.on_hand - old_on_hand,
                    previous_quantity=old_on_hand,
                    new_quantity=stock_item.on_hand,
                    reason=f"CSV import ({mode} mode)",
                )

        # Log result
        if existed:
            self.stdout.write(
                self.style.SUCCESS(
                    f"  Updated: {sku} @ {warehouse_code} - "
                    f"On Hand: {old_on_hand} → {stock_item.on_hand}"
                )
            )
            return "updated"
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"  Created: {sku} @ {warehouse_code} - On Hand: {stock_item.on_hand}"
                )
            )
            return "created"

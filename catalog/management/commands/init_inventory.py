"""
Management command to initialize multi-location inventory structure

Creates default SalesRegion and Warehouse for merchants who need to set up
the multi-location inventory system.

Usage:
    ./manage.py init_inventory --country US --currency USD --address "123 Main St" --city "New York" --postal-code "10001"
    ./manage.py init_inventory --country NZ --currency NZD --address "10 Queen St" --city "Auckland" --postal-code "1010"
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils.translation import gettext as _

from catalog.models import SalesRegion, Warehouse


class Command(BaseCommand):
    help = "Initialize default multi-location inventory structure (SalesRegion and Warehouse)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--country", type=str, required=True, help="Two-letter country code (e.g., US, NZ, SG)"
        )
        parser.add_argument(
            "--currency",
            type=str,
            required=True,
            help="Three-letter currency code (e.g., USD, NZD, SGD)",
        )
        parser.add_argument("--address", type=str, required=True, help="Warehouse address line 1")
        parser.add_argument("--city", type=str, required=True, help="City")
        parser.add_argument("--postal-code", type=str, required=True, help="Postal/ZIP code")
        parser.add_argument("--state", type=str, default="", help="State or province (optional)")
        parser.add_argument(
            "--region-name",
            type=str,
            help='Custom region name (optional, defaults to "Default Region")',
        )
        parser.add_argument(
            "--region-code",
            type=str,
            default="DEFAULT",
            help='Custom region code (optional, defaults to "DEFAULT")',
        )
        parser.add_argument(
            "--warehouse-name",
            type=str,
            help='Custom warehouse name (optional, defaults to "Main Warehouse")',
        )
        parser.add_argument(
            "--warehouse-code",
            type=str,
            default="MAIN-WH",
            help='Custom warehouse code (optional, defaults to "MAIN-WH")',
        )
        parser.add_argument("--email", type=str, help="Contact email for warehouse")
        parser.add_argument("--phone", type=str, help="Contact phone for warehouse")

    def handle(self, *args, **options):
        country = options["country"].upper()
        currency = options["currency"].upper()
        address = options["address"]
        city = options["city"]
        postal_code = options["postal_code"]
        state = options.get("state", "")
        region_name = options.get("region_name") or _("Default Region")
        region_code = options["region_code"]
        warehouse_name = options.get("warehouse_name") or _("Main Warehouse")
        warehouse_code = options["warehouse_code"]
        email = options.get("email", "")
        phone = options.get("phone", "")

        # Validate inputs
        if len(country) != 2:
            raise CommandError("Country code must be exactly 2 characters (e.g., US, NZ)")

        if len(currency) != 3:
            raise CommandError("Currency code must be exactly 3 characters (e.g., USD, NZD)")

        # Create or update SalesRegion.
        # SalesRegion.name is unique. get_or_create only inserts (and thus only
        # hits the name uniqueness constraint) when no region with region_code
        # exists yet; an existing code is updated in place and ignores
        # region_name. So only guard against a name already claimed by another
        # code when we would actually create a new region.
        if (
            not SalesRegion.objects.filter(code=region_code).exists()
            and SalesRegion.objects.filter(name=region_name).exists()
        ):
            raise CommandError(
                f'A SalesRegion named "{region_name}" already exists under a '
                "different code. Choose another --region-name, or target the "
                "existing region with its --region-code."
            )

        region, region_created = SalesRegion.objects.get_or_create(
            code=region_code,
            defaults={
                "name": region_name,
                "countries": [country],
                "default_currency": currency,
                "is_active": True,
                "priority": 100,
            },
        )

        if region_created:
            self.stdout.write(
                self.style.SUCCESS(f"✓ Created SalesRegion: {region.name} ({region.code})")
            )
        else:
            # Existing region: get_or_create ignored the defaults above, so
            # explicitly reconcile the fields the command arguments configure
            # with what was requested. Name/code/priority/is_active are
            # intentionally left untouched — the command exposes no argument
            # for them, and silently reactivating a region a merchant
            # deliberately deactivated would override their configuration.
            changes = []
            if country not in region.countries:
                region.countries.append(country)
                changes.append(f"added country {country}")
            if region.default_currency != currency:
                region.default_currency = currency
                changes.append(f"set currency to {currency}")

            if changes:
                region.save()
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Updated SalesRegion "{region.name}": {", ".join(changes)}'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f'⚠ SalesRegion "{region.name}" already matches the requested configuration'
                    )
                )

        # Create or update Warehouse. get_or_create only applies the defaults on
        # insert; an existing warehouse (matched by code) is then reconciled
        # below so a rerun never strands it under a different region or leaves
        # stale address details behind.
        warehouse, warehouse_created = Warehouse.objects.get_or_create(
            code=warehouse_code,
            defaults={
                "name": warehouse_name,
                "region": region,
                "address_line1": address,
                "address_line2": "",
                "city": city,
                "state_province": state,
                "postal_code": postal_code,
                "country": country,
                "is_active": True,
                "fulfillment_priority": 100,
                "stock_buffer_percentage": 10,
                "contact_email": email or "",
                "contact_phone": phone or "",
            },
        )

        if warehouse_created:
            self.stdout.write(
                self.style.SUCCESS(f"✓ Created Warehouse: {warehouse.name} ({warehouse.code})")
            )
        else:
            # Existing warehouse: get_or_create ignored the defaults above, so
            # explicitly reconcile only the fields the command arguments
            # configure. Fields with no corresponding argument
            # (address_line2, fulfillment_priority, stock_buffer_percentage,
            # is_active) are left untouched so a rerun never wipes merchant
            # configuration — in particular, a warehouse a merchant
            # deliberately deactivated is not silently reactivated.
            # Contact details are only overwritten when actually supplied.
            changes = []
            updates = {
                "name": warehouse_name,
                "region": region,
                "address_line1": address,
                "city": city,
                "state_province": state,
                "postal_code": postal_code,
                "country": country,
            }
            if email:
                updates["contact_email"] = email
            if phone:
                updates["contact_phone"] = phone

            for field, value in updates.items():
                if getattr(warehouse, field) != value:
                    setattr(warehouse, field, value)
                    changes.append(field)

            if changes:
                warehouse.save()
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Updated Warehouse: {warehouse.name} ({warehouse.code})")
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f'⚠ Warehouse "{warehouse.name}" already matches the requested '
                        "configuration"
                    )
                )

        # Summary
        self.stdout.write("\n" + "=" * 50)
        self.stdout.write(self.style.SUCCESS("Inventory Structure Summary:"))
        self.stdout.write("\nSalesRegion:")
        self.stdout.write(f"  Name: {region.name}")
        self.stdout.write(f"  Code: {region.code}")
        self.stdout.write(f"  Countries: {', '.join(region.countries)}")
        self.stdout.write(f"  Currency: {region.default_currency}")
        self.stdout.write(f"  Priority: {region.priority}")
        self.stdout.write("\nWarehouse:")
        self.stdout.write(f"  Name: {warehouse.name}")
        self.stdout.write(f"  Code: {warehouse.code}")
        self.stdout.write(f"  Address: {warehouse.address_line1}, {warehouse.city}")
        self.stdout.write(f"  Region: {warehouse.region.name}")
        self.stdout.write(f"  Priority: {warehouse.fulfillment_priority}")

        # Next steps
        self.stdout.write("\n" + "=" * 50)
        self.stdout.write(self.style.SUCCESS("✓ Inventory structure is ready!"))
        self.stdout.write("\nNext steps:")
        self.stdout.write("  1. Add stock for your products using Django admin")
        self.stdout.write(
            "  2. Or import stock from CSV: ./manage.py import_stock --input stock.csv"
        )
        self.stdout.write("  3. Products will now show stock availability by region")

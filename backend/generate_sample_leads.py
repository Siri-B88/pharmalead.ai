import csv
from openpyxl import Workbook

headers = [
    "company_name",
    "contact_name",
    "email",
    "city",
    "state",
    "notes"
]

leads = [
    [
        "Nova Demo Hospital",
        "Demo Officer A",
        "nova@example.com",
        "Bengaluru",
        "Karnataka",
        "Interested in oncology diagnostic equipment and requested a quotation."
    ],
    [
        "Zenith Demo Laboratory",
        "Demo Officer B",
        "zenith@example.com",
        "Mysuru",
        "Karnataka",
        "We require laboratory kits and a product demonstration."
    ],
    [
        "Prime Cardiology Clinic",
        "Demo Officer C",
        "prime@example.com",
        "Mangaluru",
        "Karnataka",
        "Ready to purchase cardiac equipment."
    ],
    [
        "Sunrise Demo Pharmacy",
        "Demo Officer D",
        "sunrise@example.com",
        "Shivamogga",
        "Karnataka",
        "Interested in vaccines and requesting a quotation."
    ],
    [
        "Global Demo Distributor",
        "Demo Officer E",
        "global@example.com",
        "Hubballi",
        "Karnataka",
        "Interested in medical devices and product details."
    ]
]

# Generate CSV

with open(
    "sample_leads.csv",
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.writer(file)
    writer.writerow(headers)
    writer.writerows(leads)


# Generate Excel with different test customers

workbook = Workbook()
sheet = workbook.active
sheet.title = "Customer Leads"

sheet.append(headers)

for lead in leads:

    row = lead.copy()

    row[0] = "Excel " + row[0]
    row[2] = "excel." + row[2]

    sheet.append(row)

workbook.save("sample_leads.xlsx")

print("CSV file generated successfully")
print("Excel file generated successfully")
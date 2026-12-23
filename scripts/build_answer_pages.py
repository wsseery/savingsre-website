#!/usr/bin/env python3
"""Build the /answers/ pages and their companion Market Notes.

Run from the repo root:  PYTHONUTF8=1 python scripts/build_answer_pages.py [--sources]

Writes (idempotent):
  answers/index.html, answers/<slug>/index.html   (code PR: answers/ is not a content path)
  blog/<slug>-december-2026.html                  (content PR: Market Notes)
  adds blog/index.html cards and sitemap.xml entries when missing
  --sources prints the "## Sourced figures" table for the PR body

Figures come ONLY from the December 20, 2026 FlexMLS Market Notes already in blog/
and from data/landing-segments.json. Nothing is computed or invented.
"""
import html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOG = ROOT / "blog"
DATE = "December 20, 2026"
BYLINE = 'By William "Bill" Seery, licensed Florida Realtor (License 3333692)'
DISCLAIMER = ('William "Bill" Seery is a licensed Florida Realtor (License 3333692). This content is not legal, '
              'tax, or financial advice. All property information is believed to be accurate but not guaranteed; '
              'buyers and sellers should verify all details independently. Equal Housing Opportunity.')
RENT_FEE = "In most rentals the landlord pays the agent fee — we'll confirm before you sign."


def rd(p):
    return Path(p).read_text(encoding="utf-8")


def post_table(slug):
    """First mkt-table of a Dec-20 note -> ({label: value}, source text)."""
    t = rd(BLOG / f"{slug}-december-2026.html")
    rows = dict(re.findall(r"<tr><td>([^<]+)</td><td>([^<]+)</td></tr>", t.split("</table>")[0]))
    src = re.search(r'<p class="source-note">Source: (.*?)</p>', t).group(1)
    return rows, html.unescape(src).rstrip(".")


def city_rents():
    t = rd(BLOG / "rent-by-city-south-florida-december-2026.html")
    rows = re.findall(r"<tr><td>([^<]+)</td><td>([^<]+)</td><td>([^<]+)</td><td>([^<]+)</td></tr>", t)
    return {r[0]: r[1:] for r in rows}


def h1_of(slug):
    return html.unescape(re.search(r"<h1>(.*?)</h1>", rd(BLOG / f"{slug}.html")).group(1))


SEG = {s["slug"]: s for s in json.loads(rd(ROOT / "data/landing-segments.json"))["segments"]}
CONDO = {f["label"]: f for f in SEG["condos-for-sale-under-500k"]["weekly"]["figures"]}

T = {k: post_table(s) for k, s in {
    "bs": "boca-raton-homes-for-sale", "br": "boca-raton-homes-for-rent", "ds": "delray-beach-homes-for-sale",
    "js": "jupiter-homes-for-sale", "fr": "fort-lauderdale-homes-for-rent",
    "sr": "homes-for-sale-spanish-river-high-school-zone", "wb": "homes-for-sale-west-boca-raton-high-school-zone",
    "p55": "55-plus-community-homes-for-sale-palm-beach-broward"}.items()}
BS, BR, DS, JS, FR, SR, WB, P55 = (T[k][0] for k in ("bs", "br", "ds", "js", "fr", "sr", "wb", "p55"))
SRC = {k: v[1] for k, v in T.items()}
CR = city_rents()
SRC_RENT_CITY = "FlexMLS saved searches WSS-LP-RENT-<City> (Residential lease, annual, any rent), run December 20, 2026"
SRC_CONDO = CONDO["Active listings"]["source"]
SRC_CONDO_NOTE = ("FlexMLS saved search WSS-LP-RES-Condo500K, run December 20, 2026; "
                  "MIAMI REALTORS, Palm Beach County October 2026 report, November 16, 2026")


def kv(d, keys):
    return [[k, d[k]] for k in keys]


SALE = ["Active listings", "Median asking price", "Median days on market"]
RENT = ["Rentals listed", "Median asking rent (monthly)", "Median days on market"]
MORE_SALE = SALE + ["Listings with a price change"]
MORE_RENT = RENT + ["Listings with a rent change"]
RENT_ASK = BR["Median asking rent (monthly)"]

PAGES = [
 dict(slug="rent-or-buy-in-boca-raton", q="Is it better to rent or buy in Boca Raton?", lst="boca-raton-homes-for-sale",
  cta="See Boca Raton homes for sale", cat="Buying",
  title="Rent or Buy in Boca Raton? Prices and Rents, December 2026",
  answer=f"It depends on how long you will stay and what you can afford each month. On December 20, 2026, Boca Raton's median asking rent was {RENT_ASK} a month, and its median asking price to buy was {BS['Median asking price']}. Buying adds insurance, association fees, taxes and repairs; renting leaves those to the landlord.",
  headers=["Measure", "Buy", "Rent"],
  rows=[["Listings", BS["Active listings"], BR["Rentals listed"]],
        ["Median asking price / monthly rent", BS["Median asking price"], RENT_ASK],
        ["Median days on market", BS["Median days on market"], BR["Median days on market"]]],
  source=SRC["bs"] + "; " + SRC["br"],
  sections=[("What the two numbers do and don't tell you", [
      "A median asking price and a median asking rent cover every kind of home in the city, from studios to large houses, so they are not a like-for-like comparison. Compare a rental and a purchase with the same bedrooms, baths and location.",
      "When you buy, add the costs that sit on top of the price: homeowners or condo insurance, flood insurance if the property is in a flood zone, association fees and assessments, property taxes and maintenance. Ask for current quotes and association budgets before you decide.",
      RENT_FEE]),
      ("Questions to settle first", [
      "How long will you stay? How much cash can you put toward a purchase? Would the monthly cost of owning, including insurance and fees, fit your budget? A short stay or an uncertain plan often favors renting; a long stay in a home you like can favor buying."])],
  faqs=[("Is renting cheaper than buying in Boca Raton?", "The answer depends on the home, the loan, insurance and association costs. Compare real quotes for a specific property rather than relying on medians."),
        ("What costs come with owning a home in Boca Raton besides the mortgage?", "Insurance, association fees and any special assessments, property taxes and maintenance. Flood insurance may also be needed depending on the flood zone."),
        ("Does the landlord or the tenant pay the agent fee on a Boca Raton rental?", RENT_FEE),
        ("How do I see what is for sale or for rent right now?", "Use the weekly-updated listing pages on this site for Boca Raton homes for sale and homes for rent, or ask Bill for a custom search.")],
  related=["boca-raton-homes-for-sale-december-2026", "boca-raton-homes-for-rent-december-2026"],
  note_head="Rent or Buy in Boca Raton: The December 20 Numbers", note_dek=f"On December 20, Boca Raton's median asking rent was {RENT_ASK} a month and its median asking price to buy was {BS['Median asking price']}.",
  take=["The two medians cover different mixes of homes; compare like with like.", "Price in insurance, association fees and taxes before you choose to buy."],
  cta_title="Compare Boca Raton listings", cta_text="Get the full list now and new listings every Monday."),

 dict(slug="how-much-does-it-cost-to-rent-in-boca-raton", q="How much does it cost to rent a home in Boca Raton?", lst="boca-raton-homes-for-rent",
  cta="See Boca Raton rentals", cat="Renting",
  title="How Much Is Rent in Boca Raton? December 2026 Asking Rents",
  answer=f"On December 20, 2026, the median asking rent for an annual lease in Boca Raton was {RENT_ASK} a month, across {BR['Rentals listed']} rentals listed in the MLS. The median listing had been available {BR['Median days on market']} days. Rents vary widely by size, building and location. {RENT_FEE}",
  headers=["Measure", "Value"], rows=kv(BR, MORE_RENT), source=SRC["br"],
  sections=[("What affects the rent", [
      "The median mixes studios, condos, townhomes and large houses. A waterfront house and a one-bedroom condo sit in the same search, so look at homes with the same bedrooms and baths as the one you want.",
      "Many condos and communities require an association application and approval before move-in, which can add time. Have a photo ID and proof of income ready, and expect credit and background checks."])],
  faqs=[("What is the average rent in Boca Raton?", "This page reports the median asking rent from MLS listings, which is a middle value rather than an average. See the table for the December 20, 2026 figure."),
        ("Who pays the agent fee when renting in Boca Raton?", RENT_FEE),
        ("How long does it take to rent a home in Boca Raton?", "The table shows the median days listings had been available. Condo and community approvals can add time after you apply."),
        ("What do I need to apply for a rental?", "Typically a photo ID, proof of income and consent to credit and background checks. Some associations add their own application.")],
  related=["boca-raton-homes-for-rent-december-2026", "rent-by-city-south-florida-december-2026"],
  note_head="Boca Raton Rent: What Landlords Are Asking, December 20", note_dek=f"On December 20, the median asking rent in Boca Raton was {RENT_ASK} a month across {BR['Rentals listed']} annual rentals.",
  take=["Compare homes with the same bedrooms, baths and parking.", "Apply early where an association must approve tenants."],
  cta_title="See every Boca Raton rental", cta_text="Get the full list now and new rentals every Monday."),

 dict(slug="how-much-do-homes-cost-in-delray-beach", q="How much do homes cost in Delray Beach?", lst="delray-beach-homes-for-sale",
  cta="See Delray Beach homes for sale", cat="Buying",
  title="How Much Do Homes Cost in Delray Beach? December 2026",
  answer=f"On December 20, 2026, the median asking price for homes, condos and townhomes for sale in Delray Beach was {DS['Median asking price']}, across {DS['Active listings']} active MLS listings. The median listing had been on the market {DS['Median days on market']} days. Because condos and houses are mixed together, the price for the type of home you want will differ.",
  headers=["Measure", "Value"], rows=kv(DS, MORE_SALE), source=SRC["ds"],
  sections=[("Reading the median", [
      "The search covers every residential listing in the city: single-family homes, condominiums, townhomes and villas at any price. A median across all of them says more about the mix of listings than about any one kind of home.",
      "Prices, association rules, insurance costs and flood zones change from one neighborhood to the next. Compare recent sales nearby before you make an offer."])],
  faqs=[("What is the median price of a home in Delray Beach?", "The table gives the median asking price of active MLS listings on December 20, 2026. It is an asking price, not a sale price."),
        ("Can I negotiate on a Delray Beach home?", "Often yes. Many listings have changed price since they were listed, and recent sales nearby show how much room there is."),
        ("What should I check before buying a condo in Delray Beach?", "The association's budget and reserves, any special assessments, milestone inspection reports, insurance and rules on rentals and pets."),
        ("Is renting an option in Delray Beach?", "Yes. The site has a weekly-updated page of Delray Beach homes for rent.")],
  related=["delray-beach-homes-for-sale-december-2026", "boca-raton-delray-beach-home-values-december-2026"],
  note_head="Delray Beach Home Prices: The December 20 Snapshot", note_dek=f"On December 20, Delray Beach's median asking price was {DS['Median asking price']} across {DS['Active listings']} active listings.",
  take=["Ask for the median for the type and price range you want.", "Get insurance quotes early; roof age and flood zone drive the cost."],
  cta_title="See every Delray Beach listing", cta_text="Get the full list now and new listings every Monday."),

 dict(slug="which-homes-are-zoned-for-spanish-river-high-school", q="Which homes for sale are zoned for Spanish River High School?", lst="homes-for-sale-spanish-river-high-school-zone",
  cta="Homes zoned for Spanish River High", cat="Buying",
  title="Homes Zoned for Spanish River High School, December 2026",
  answer=f"On December 20, 2026, the MLS showed {SR['Active listings']} active listings that name Spanish River Community High School, at a median asking price of {SR['Median asking price']}. The school is entered by the listing agent and can be wrong, so confirm the assignment for each address with the School District of Palm Beach County.",
  headers=["Measure", "Value"], rows=kv(SR, MORE_SALE), source=SRC["sr"],
  sections=[("How to verify a school zone", [
      "The zone generally covers north and central Boca Raton. Start with the district's boundary lookup for each address on your shortlist, then compare homes on condition, insurance and association rules as you would anywhere else.",
      "Attendance zones, magnet and choice programs change over time. This page does not rate schools; the Florida Department of Education publishes school grades each year."])],
  faqs=[("How do I know which high school a house is zoned for?", "Check the address with the School District of Palm Beach County. The school named on a listing is entered by the listing agent and can be out of date."),
        ("Does this page rate the school?", "No. It lists homes whose MLS record names the school and does not rate or rank schools."),
        ("Are most of these listings condos?", "The median is well below the overall Boca Raton market, which suggests many are condos and townhomes. Ask for the type you want."),
        ("Can zones change?", "Yes. Attendance zones and choice programs can change, so verify before you rely on one.")],
  related=["homes-for-sale-spanish-river-high-school-zone-december-2026", "homes-for-sale-by-high-school-zone-boca-raton-jupiter-december-2026"],
  note_head="Spanish River High Zone Homes: The December 20 Numbers", note_dek=f"On December 20, {SR['Active listings']} active listings named Spanish River Community High School, at a median asking price of {SR['Median asking price']}.",
  take=["Verify the school with the district for every address.", "Ask for the median of the home type you want."],
  cta_title="See every Spanish River High listing", cta_text="Get the full list now and new listings every Monday."),

 dict(slug="which-homes-are-zoned-for-west-boca-raton-high-school", q="Which homes for sale are zoned for West Boca Raton High School?", lst="homes-for-sale-west-boca-raton-high-school-zone",
  cta="Homes zoned for West Boca Raton High", cat="Buying",
  title="Homes Zoned for West Boca Raton High School, December 2026",
  answer=f"On December 20, 2026, the MLS showed {WB['Active listings']} active listings that name West Boca Raton Community High School, at a median asking price of {WB['Median asking price']}. The school is entered by the listing agent and can be wrong, so confirm each address with the School District of Palm Beach County.",
  headers=["Measure", "Value"], rows=kv(WB, MORE_SALE), source=SRC["wb"],
  sections=[("How to verify a school zone", [
      "The zone generally covers west of Boca Raton, in unincorporated Palm Beach County. Check the district's boundary lookup for every address on your shortlist.",
      "Attendance zones, magnet and choice programs change over time. This page does not rate schools."])],
  faqs=[("How do I confirm a home's high school?", "Ask the School District of Palm Beach County to confirm the assignment for the exact address."),
        ("Is West Boca Raton High in the city of Boca Raton?", "The zone generally covers areas west of the city, in unincorporated Palm Beach County. Confirm the address."),
        ("Does this page rank schools?", "No. It lists homes whose MLS record names the school."),
        ("Can I search by another school zone?", "Yes. The site also has pages for Spanish River, Boca Raton and Jupiter high school zones.")],
  related=["homes-for-sale-west-boca-raton-high-school-zone-december-2026", "homes-for-sale-by-high-school-zone-boca-raton-jupiter-december-2026"],
  note_head="West Boca Raton High Zone Homes: The December 20 Numbers", note_dek=f"On December 20, {WB['Active listings']} active listings named West Boca Raton Community High School, at a median asking price of {WB['Median asking price']}.",
  take=["Verify the school with the district for every address.", "Compare homes on condition, insurance and association rules."],
  cta_title="See every West Boca Raton High listing", cta_text="Get the full list now and new listings every Monday."),

 dict(slug="how-much-do-55-plus-community-homes-cost-in-south-florida", q="How much do homes in 55+ communities cost in Palm Beach and Broward?", lst="55-plus-community-homes-for-sale",
  cta="See 55+ community homes for sale", cat="55+",
  title="What 55+ Community Homes Cost in Palm Beach and Broward, December 2026",
  answer=f"On December 20, 2026, the median asking price for homes in 55+ communities across Palm Beach and Broward counties was {P55['Median asking price']}, with {P55['Active listings']} active MLS listings. Most are condos and villas. Monthly association fees, insurance and each community's age rules matter as much as the price.",
  headers=["Measure", "Value"], rows=kv(P55, MORE_SALE), source=SRC["p55"],
  sections=[("Before you buy in a 55+ community", [
      "The Senior Community field is filled in by each listing agent, so confirm a community's age and occupancy rules in its association documents. Rules can limit guests, pets and rentals, and can affect who may live in the home later.",
      "Ask for the association budget, the monthly fee and what it covers, any special assessments, and how fee increases are decided. Get insurance quotes for the specific home."])],
  faqs=[("What does a home in a 55+ community cost in South Florida?", "The table gives the median asking price for Palm Beach and Broward listings marked as senior communities. Prices vary widely by community and home type."),
        ("Are 55+ communities cheaper?", "The median here is below the overall market because most listings are condos and villas, but fees and insurance add to monthly cost."),
        ("What rules should I ask about?", "Minimum ages for residents, guest stays, pets, rentals and what happens if an heir does not meet the age rule."),
        ("How do I check that a community is really 55+?", "Read the association's governing documents; the MLS field is entered by the listing agent.")],
  related=["55-plus-community-homes-for-sale-palm-beach-broward-december-2026", "budget-friendly-55-plus-communities-december-2026"],
  note_head="What 55+ Communities Cost: The December 20 Numbers", note_dek=f"On December 20, the median asking price in 55+ communities across Palm Beach and Broward was {P55['Median asking price']}, across {P55['Active listings']} listings.",
  take=["Budget for the association fee, not only the price.", "Confirm age and occupancy rules in writing before you offer."],
  cta_title="See 55+ community listings", cta_text="Get the full list now and new listings every Monday."),

 dict(slug="how-do-i-rent-out-my-home-in-palm-beach-county", q="What rent can I ask for my home in Palm Beach County and South Florida?", lst="list-your-rental-property",
  cta="Get a rent estimate", cat="Landlords",
  title="What Rent Can I Ask for My Home in South Florida? December 2026",
  answer=f"On December 20, 2026, median asking rents for annual leases ranged from {CR['West Palm Beach'][1]} a month in West Palm Beach to {CR['Palm Beach Gardens'][1]} in Palm Beach Gardens, based on MLS rentals. Your rent depends on size, condition, location and association rules, so ask for an estimate for your specific home.",
  headers=["City", "Rentals listed", "Median asking rent (monthly)", "Median days listed"],
  rows=[[c, v[0], v[1], v[2]] for c, v in CR.items()], source=SRC_RENT_CITY, keep_cities=("West Palm Beach", "Palm Beach Gardens", "Boca Raton"),
  sections=[("How to set an asking rent", [
      "Medians mix every size of rental. Look at homes with the same bedrooms, baths, parking and condition as yours, and check how many days they have been listed.",
      "If your home is in a condo or community, check the association's lease rules, application process and any minimum lease length before you list."]),
      ("Fees", [RENT_FEE])],
  faqs=[("How do I decide what rent to ask?", "Compare current listings for similar homes nearby and check how long they have been available. Bill can send a suggested asking rent for your property."),
        ("Does the landlord pay the agent fee?", RENT_FEE),
        ("Do associations restrict renting?", "Many condos and communities require tenant approval and set minimum lease terms. Read the governing documents before you list."),
        ("What happens after I ask for an estimate?", "Bill replies personally with a suggested asking rent and next steps. There is no obligation.")],
  related=["rent-by-city-south-florida-december-2026", "boca-raton-homes-for-rent-december-2026"],
  note_head="What Rent Can a South Florida Landlord Ask? December 20 Medians", note_dek=f"On December 20, median asking rents ran from {CR['West Palm Beach'][1]} a month in West Palm Beach to {CR['Palm Beach Gardens'][1]} in Palm Beach Gardens.",
  take=["Compare like with like: bedrooms, baths and parking.", "Check association lease rules before you list."],
  cta_title="Renting out a home?", cta_text="Tell Bill about the property and he'll reply with a suggested asking rent."),

 dict(slug="are-condos-under-500k-in-south-florida-worth-buying", q="Are condos under $500K in South Florida worth buying?", lst="condos-for-sale-under-500k",
  cta="See condos under $500K", cat="Buying",
  title="Are South Florida Condos Under $500K Worth Buying? December 2026",
  answer=f"It depends on the building, not just the price. On December 20, 2026, the MLS showed {CONDO['Active listings']['value']} water-view condos listed up to $500K as updated or remodeled, at a median asking price of {CONDO['Median list price']['value']}. Review each association's budget, reserves, assessments and inspection reports before you offer.",
  headers=["Measure", "Value"],
  rows=[[l, CONDO[l]["value"]] for l in ["Active listings", "Median list price", "Median days on market", "Share of listings with a price change",
                                          "Palm Beach median condo sale price, Oct 2026", "Palm Beach condo months of supply, Oct 2026"]],
  source=SRC_CONDO_NOTE, note_rows=4,
  sections=[("What to review before buying a condo", [
      "Ask for the association's budget and reserve study, milestone or structural inspection reports, any current or approved special assessments, insurance coverage, and rules on rentals and pets.",
      "“Updated or remodeled” is a Property Condition value a listing agent selects in the MLS. It does not describe the scope or quality of the work, so ask for details and have the unit inspected."]),
      ("Why prices vary", [
      "Inventory, association fees and assessments in some older buildings, and insurance costs have all affected condo pricing. Conditions vary building by building."])],
  faqs=[("Why are some condo prices falling?", "Rising inventory, higher association fees and assessments in some older buildings, and insurance costs have all affected condo pricing. Conditions vary building by building."),
        ("What does updated or remodeled mean in the MLS?", "It is the Property Condition a listing agent selects. It does not describe the scope or quality of the work."),
        ("Can I negotiate below the asking price?", "Often yes. Days on market, the building's financial health and recent sales in the same building all shape how much room there is."),
        ("What is a milestone inspection?", "A structural inspection required for older Florida condo buildings. Ask for the report and the association's reserve plan.")],
  related=["florida-condo-milestone-inspection-and-sirs", "condo-vs-house-south-florida-september-2026"],
  note_head="Condos Under $500K: What to Check Before You Offer", note_dek=f"On December 20, {CONDO['Active listings']['value']} water-view condos up to $500K were listed as updated or remodeled, at a median asking price of {CONDO['Median list price']['value']}.",
  take=["The building's finances matter as much as the unit.", "Have any “remodeled” unit inspected."],
  cta_title="See condos under $500K", cta_text="Get the full list now and new listings every Monday."),

 dict(slug="how-much-do-homes-cost-in-jupiter-florida", q="How much do homes cost in Jupiter, Florida?", lst="jupiter-homes-for-sale",
  cta="See Jupiter homes for sale", cat="Buying",
  title="How Much Do Homes Cost in Jupiter, FL? December 2026",
  answer=f"On December 20, 2026, the median asking price for homes, condos and townhomes for sale in Jupiter, Florida was {JS['Median asking price']}, across {JS['Active listings']} active MLS listings. The median listing had been on the market {JS['Median days on market']} days. Waterfront, house and condo prices differ, so compare the type you want.",
  headers=["Measure", "Value"], rows=kv(JS, MORE_SALE), source=SRC["js"],
  sections=[("Buying in Jupiter", [
      "Jupiter covers the beaches, the Intracoastal and the neighborhoods west of US-1. Prices, association rules, insurance costs and flood zones can change a lot from one neighborhood to the next, so compare recent sales nearby before you make an offer.",
      "Renting first? The site has a weekly-updated page of Jupiter homes for rent."])],
  faqs=[("What is the median home price in Jupiter, FL?", "The table gives the median asking price of active MLS listings on December 20, 2026. It is an asking price, not a sale price."),
        ("Is there room to negotiate in Jupiter?", "Often. Many listings have changed price since they were listed, and recent nearby sales show how much."),
        ("What affects insurance costs for a Jupiter home?", "Roof age, impact windows and flood zone are major factors. Get quotes early."),
        ("Can I rent in Jupiter instead?", "Yes. See the Jupiter homes for rent page, updated weekly.")],
  related=["jupiter-homes-for-sale-december-2026", "homes-for-sale-by-city-south-florida-december-2026"],
  note_head="Jupiter Home Prices: The December 20 Snapshot", note_dek=f"On December 20, Jupiter's median asking price was {JS['Median asking price']} across {JS['Active listings']} active listings.",
  take=["Ask for the median for the home type you want.", "Get insurance quotes early."],
  cta_title="See every Jupiter listing", cta_text="Get the full list now and new listings every Monday."),

 dict(slug="how-much-does-it-cost-to-rent-in-fort-lauderdale", q="How much does it cost to rent a home in Fort Lauderdale?", lst="fort-lauderdale-homes-for-rent",
  cta="See Fort Lauderdale rentals", cat="Renting",
  title="How Much Is Rent in Fort Lauderdale? December 2026 Asking Rents",
  answer=f"On December 20, 2026, the median asking rent for an annual lease in Fort Lauderdale was {FR['Median asking rent (monthly)']} a month, across {FR['Rentals listed']} rentals listed in the MLS. The median listing had been available {FR['Median days on market']} days. {RENT_FEE}",
  headers=["Measure", "Value"], rows=kv(FR, MORE_RENT), source=SRC["fr"],
  sections=[("Before you apply", [
      "Have a photo ID and proof of income ready, and expect credit and background checks. Many condos and communities also require an association application and approval before move-in, which can take extra time, so apply early.",
      "The median mixes every size of rental; compare homes with the same bedrooms, baths and parking."])],
  faqs=[("What is the average rent in Fort Lauderdale?", "This page reports the median asking rent from MLS listings, a middle value rather than an average. See the table."),
        ("Who pays the agent fee on a Fort Lauderdale rental?", RENT_FEE),
        ("Can I negotiate the rent?", "Often. Many rentals have changed their asking rent since listing, so ask what the landlord would accept for a longer lease."),
        ("Should I buy instead?", "The site has a weekly-updated page of Fort Lauderdale homes for sale to compare.")],
  related=["fort-lauderdale-homes-for-rent-december-2026", "rent-by-city-south-florida-december-2026"],
  note_head="Fort Lauderdale Rent: What Landlords Are Asking, December 20", note_dek=f"On December 20, the median asking rent in Fort Lauderdale was {FR['Median asking rent (monthly)']} a month across {FR['Rentals listed']} annual rentals.",
  take=["Compare homes with the same bedrooms, baths and parking.", "Ask what the landlord would accept for a longer lease."],
  cta_title="See every Fort Lauderdale rental", cta_text="Get the full list now and new rentals every Monday."),
]

for p in PAGES:
    p["note_slug"] = f"{p['slug']}-december-2026"
    n = len(re.findall(r"\S+", p["answer"]))
    assert 40 <= n <= 60, (p["slug"], n)
    for r in p["related"]:
        assert (BLOG / f"{r}.html").exists(), r

# ---- shell ---------------------------------------------------------------
TPL = rd(ROOT / "_templates/blog-post.html.tpl")
TPL = re.sub(r"<!--\n  SavingsRE Market Notes.*?-->\n", "", TPL, count=1, flags=re.S)
HEAD, _rest = TPL.split('<main class="blog-wrap market-note">', 1)
TAIL = _rest.split("</main>", 1)[1]


def e(s):
    return html.escape(s, quote=True)


def faq_ld(faqs):
    d = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>\n"


def shell(title, desc, url, faqs, deep):
    h = HEAD.replace("{{TITLE}}", e(title)).replace("{{DESCRIPTION}}", e(desc))
    h = h.replace("https://savingsre.com/blog/{{SLUG}}.html", url)
    t = TAIL
    if deep:  # answers/<slug>/index.html is two levels down
        def fix(s):
            return re.sub(r'(href|src)="\.\./', r'\1="../../', s).replace('href="./"', 'href="../../blog/"')
        h, t = fix(h), fix(t)
    if faqs:
        h = h.replace("</head>", faq_ld(faqs) + "</head>")
    return h, t


def table(headers, rows):
    th = "".join(f"<th>{e(x)}</th>" for x in headers)
    body = "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>\n" for r in rows)
    return f"<thead><tr>{th}</tr></thead>\n<tbody>\n{body}</tbody>"


def page_html(p):
    url = f"https://savingsre.com/answers/{p['slug']}/"
    desc = p["answer"] if len(p["answer"]) <= 158 else p["answer"][:155].rsplit(" ", 1)[0] + "…"
    h, t = shell(p["title"], desc, url, p["faqs"], True)
    rel = "".join(f'<li><a href="../../blog/{r}.html">{e(h1_of(r))}</a></li>\n' for r in p["related"])
    rel += f'<li><a href="../../blog/{p["note_slug"]}.html">{e(p["note_head"])}</a></li>\n'
    secs = "".join(f"<h2>{e(hd)}</h2>\n" + "".join(f"<p>{e(x)}</p>\n" for x in ps) for hd, ps in p["sections"])
    faqs = "".join(f"<h3>{e(q)}</h3>\n<p>{e(a)}</p>\n" for q, a in p["faqs"])
    main = f'''<main class="blog-wrap market-note">
<article class="post">
<a href="../" class="back">&larr; All answers</a>
<div class="post-meta"><span class="post-cat">{e(p["cat"])}</span> &nbsp; Updated {DATE}</div>
<h1>{e(p["q"])}</h1>
<p class="dek">{e(p["answer"])}</p>
<p class="source-note">{e(BYLINE)}</p>

<table class="mkt-table">
<caption>Key figures (Dec 20, 2026)</caption>
{table(p["headers"], p["rows"])}
</table>
<p class="source-note">Source: {e(p["source"])}.</p>

{secs}
<h2>Frequently asked questions</h2>
{faqs}
<h2>Related Market Notes</h2>
<ul>
{rel}</ul>

<div class="cta-box">
  <div class="cta-title">{e(p["cta_title"])}</div>
  <p>{e(p["cta_text"])}</p>
  <a href="../../listings/{p["lst"]}/" class="btn-gold" data-cta>{e(p["cta"])}</a>
</div>

<div class="disclaimer">{e(DISCLAIMER)}</div>
</article>
</main>'''
    return h + main + t


def note_rows(p):
    rows = p["rows"]
    if "keep_cities" in p:
        rows = [r for r in rows if r[0] in p["keep_cities"]]
    if "note_rows" in p:
        rows = rows[:p["note_rows"]]
    return rows


def note_html(p):
    url = f"https://savingsre.com/blog/{p['note_slug']}.html"
    h, t = shell(p["note_head"], p["note_dek"], url, None, False)
    main = f'''<main class="blog-wrap market-note">
<article class="post">
<a href="./" class="back">&larr; All Market Notes</a>
<div class="post-meta"><span class="post-cat">{e(p["cat"])}</span> &nbsp; {DATE}</div>
<h1>{e(p["note_head"])}</h1>
<p class="dek">{e(p["note_dek"])}</p>

<h2>The short answer</h2>
<p>{e(p["answer"])}</p>
<p>The full question-and-answer page: <a href="../answers/{p["slug"]}/">{e(p["q"])}</a></p>

<table class="mkt-table">
<caption>{e(p["q"])} (Dec 20, 2026)</caption>
{table(p["headers"], note_rows(p))}
</table>
<p class="source-note">Source: {e(p["source"])}.</p>

<div class="take">
  <strong>The SavingsRE take</strong>
  <ul>
''' + "".join(f"    <li>{e(x)}</li>\n" for x in p["take"]) + f'''  </ul>
</div>

<div class="cta-box">
  <div class="cta-title">{e(p["cta_title"])}</div>
  <p>{e(p["cta_text"])}</p>
  <a href="../listings/{p["lst"]}/" class="btn-gold" data-cta>{e(p["cta"])}</a>
</div>

<div class="disclaimer">{e(DISCLAIMER)}</div>
</article>
</main>'''
    return h + main + t


def hub_html():
    h, t = shell("Answers: South Florida Real Estate Questions",
                 "Direct answers to common South Florida real estate questions on renting, buying, school zones, 55+ communities and landlords, with MLS figures dated December 20, 2026.",
                 "https://savingsre.com/answers/", None, True)
    items = "".join(f'<li><a href="{p["slug"]}/">{e(p["q"])}</a></li>\n' for p in PAGES)
    main = f'''<main class="blog-wrap market-note">
<article class="post">
<a href="../blog/" class="back">&larr; Market Notes</a>
<div class="post-meta"><span class="post-cat">Answers</span> &nbsp; Updated {DATE}</div>
<h1>South Florida Real Estate: Questions and Answers</h1>
<p class="dek">Short, sourced answers to questions buyers, renters and landlords ask, each with the MLS figures behind it.</p>
<p class="source-note">{e(BYLINE)}</p>
<ul>
{items}</ul>

<div class="cta-box">
  <div class="cta-title">Search every South Florida listing</div>
  <p>Browse every search by town, school zone, rentals and investment property.</p>
  <a href="../listings/" class="btn-gold" data-cta>Browse all searches</a>
</div>

<div class="disclaimer">{e(DISCLAIMER)}</div>
</article>
</main>'''
    return h + main + t


def card(p):
    return f'''<a class="bcard" href="{p["note_slug"]}.html" style="text-decoration:none">
<span class="post-cat">{e(p["cat"])}</span>
<h3>{e(p["note_head"])}</h3>
<p>{e(p["note_dek"])}</p>
<span class="more">Read &rarr;</span>
<span class="source-note">{DATE}</span>
</a>
'''


def sources_md():
    out = ["## Sourced figures", "", "| # | Figure | Source | Link |", "|---|---|---|---|"]
    seen = set()

    def add(fig, src, link):
        if (fig, src) in seen:
            return
        seen.add((fig, src))
        out.append(f"| {len(seen)} | {fig} | {src.replace('|', '/')} | {link} |")

    for p in PAGES:
        link = "https://savingsre.com/blog/" + p["related"][0] + ".html"
        if p["slug"].startswith("are-condos"):
            for r in p["rows"]:
                add(f"{r[1]} ({r[0]})", CONDO[r[0]]["source"], "https://savingsre.com/listings/condos-for-sale-under-500k/")
            continue
        for r in p["rows"]:
            for c, val in enumerate(r[1:], 1):
                label = r[0] if len(p["headers"]) == 2 else f"{r[0]}, {p['headers'][c]}"
                add(f"{val} ({label})", p["source"], link)
    add("20 (day in 'December 20, 2026' and 'Dec 20, 2026')", "Date the FlexMLS searches were run", "https://savingsre.com/blog/")
    add("16 (day in 'November 16, 2026')", "MIAMI REALTORS report date, Palm Beach County October 2026 report", "https://miamirealtors.com/2026/11/16/palm-beach-county-condo-sales-post-year-over-year-increase/")
    add("500K ($500K price ceiling of the condo search)", "FlexMLS saved search WSS-LP-RES-Condo500K criteria", "https://savingsre.com/listings/condos-for-sale-under-500k/")
    add("55 (age threshold of the 55+ community search)", "Senior Community field, FlexMLS saved search WSS-LP-RES-55Plus", "https://savingsre.com/listings/55-plus-community-homes-for-sale/")
    add("3333692 (FL real estate licence)", "Bill Seery's licence, per the site footer and disclaimer", "https://savingsre.com/about.html")
    return "\n".join(out)


def llms_txt():
    cats = {}
    for sg in SEG.values():
        cats.setdefault(sg["category"], []).append(sg)
    names = {"residential-sale": "Homes and condos for sale", "residential-lease": "Homes for rent",
             "multifamily": "Multifamily and investment properties", "commercial-sale": "Commercial properties for sale",
             "commercial-lease": "Commercial space for lease"}
    out = ["# SavingsRE", "",
           "> Savings RE (United Realty Group) is a South Florida real estate brokerage run by William \"Bill\" Seery, "
           "a licensed Florida Realtor (License 3333692). It covers Palm Beach, Broward and Miami-Dade counties: "
           "homes, condos, rentals, 55+ communities, multifamily and commercial space. Listing figures come from the "
           "MLS (FlexMLS) and are refreshed weekly. Nothing here is legal, tax or financial advice.", "",
           "## Answers", "Short, sourced answers to common questions, each with the MLS figures behind it (December 20, 2026).", "",
           f"- [All answers](https://savingsre.com/answers/): index of question-and-answer pages"]
    out += [f"- [{p['q']}](https://savingsre.com/answers/{p['slug']}/): {p['answer']}" for p in PAGES]
    out += ["", "## Market Notes", "Weekly market commentary with dated MLS figures.", "",
            "- [All Market Notes](https://savingsre.com/blog/): index of every note"]
    out += [f"- [{p['note_head']}](https://savingsre.com/blog/{p['note_slug']}.html): {p['note_dek']}" for p in PAGES]
    out += ["", "## Listing pages", "Weekly-updated search pages; each links to every active listing and takes a sign-up for new listings.", "",
            "- [All listing pages](https://savingsre.com/listings/): index of every search"]
    # City pages (Wave 1, 2026-12-23): /listings/<city>/ for every city that has a city-tagged search.
    import importlib.util
    spec = importlib.util.spec_from_file_location("blp", ROOT / "scripts" / "build_landing_pages.py")
    blp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(blp)
    hubs = blp.hub_cities(list(SEG.values()))
    if hubs:
        out += ["", "### City pages", ""]
        out += [f"- [{blp.CITIES[c][0]} Real Estate](https://savingsre.com/listings/{c}/): {blp.city_offer(c, list(SEG.values()))} "
                f"in {blp.CITIES[c][0]}, {blp.CITIES[c][1]}" for c in hubs]
    for c in ("residential-sale", "residential-lease", "multifamily", "commercial-sale", "commercial-lease"):
        if c in cats:
            out += ["", f"### {names[c]}", ""]
            out += [f"- [{sg['short']}](https://savingsre.com/listings/{sg['slug']}/): {sg['subhead']}" for sg in cats[c]]
    out += ["", "## Contact", "", "- [About](https://savingsre.com/about.html)", "- Email: bill@savingsre.com", ""]
    return "\n".join(out)


def main():
    mode = next((a.split("=")[1] for a in sys.argv if a.startswith("--only=")), "all")
    code, content = mode in ("all", "code"), mode in ("all", "content")
    if code:
        (ROOT / "answers").mkdir(exist_ok=True)
        (ROOT / "answers/index.html").write_text(hub_html(), encoding="utf-8", newline="\n")
    for p in PAGES:
        if code:
            d = ROOT / "answers" / p["slug"]
            d.mkdir(exist_ok=True)
            (d / "index.html").write_text(page_html(p), encoding="utf-8", newline="\n")
        if content:
            (BLOG / f"{p['note_slug']}.html").write_text(note_html(p), encoding="utf-8", newline="\n")
    if content:
        bi = rd(BLOG / "index.html")
        for p in reversed(PAGES):
            if p["note_slug"] not in bi:
                bi = bi.replace('<div class="card-grid">\n', '<div class="card-grid">\n' + card(p), 1)
        (BLOG / "index.html").write_text(bi, encoding="utf-8", newline="\n")
    if code:
        (ROOT / "llms.txt").write_text(llms_txt(), encoding="utf-8", newline="\n")
    sm = rd(ROOT / "sitemap.xml")

    def url(loc, pr):
        return (f"<url><loc>https://savingsre.com/{loc}</loc><lastmod>2026-12-20</lastmod>"
                f"<changefreq>monthly</changefreq><priority>{pr}</priority></url>\n")
    if code:  # answers go after the homepage entry; notes go at the end, so the two PRs never touch the same lines
        add = "".join(url(l, "0.8") for l in ["answers/"] + [f"answers/{p['slug']}/" for p in PAGES]
                      if f"/{l}</loc>" not in sm)
        first = sm.index("</url>\n") + len("</url>\n")
        sm = sm[:first] + add + sm[first:]
    if content:
        add = "".join(url(f"blog/{p['note_slug']}.html", "0.7") for p in PAGES
                      if f"/blog/{p['note_slug']}.html</loc>" not in sm)
        sm = sm.replace("</urlset>", add + "</urlset>")
    (ROOT / "sitemap.xml").write_text(sm, encoding="utf-8", newline="\n")
    if "--sources" in sys.argv:
        print(sources_md())


if __name__ == "__main__":
    main()

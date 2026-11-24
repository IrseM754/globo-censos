# Permission request — Central Statistical Bureau of Latvia (CSP)

> **Draft for the project owner to review and send.** The agent does not send e-mails.
> Fill in the placeholders in square brackets. Licence situation as recorded in the source's
> SOURCE.md (QUESTIONS.md Q17):
>
> - no reuse licence found on the portal (the terms page is rendered client-side and no licence statement could be retrieved; QUESTIONS.md Q17). Figures are shown citing the source: Official Statistics Portal of Latvia, Central Statistical Bureau. Raw files not versioned (CLAUDE.md): regenerate with pipeline/download_csp_latvia.py.
> - no reuse licence found on the portal (QUESTIONS.md Q17). Shown citing the source: Official Statistics Portal of Latvia, Central Statistical Bureau, Population and Housing Census 2011. Raw files not versioned: regenerate with pipeline/download_csp_latvia_census2011.py.

**To:** Contact address listed on https://stat.gov.lv (contact page).
**Subject:** Request for permission to reuse census data on a public interactive map

Dear Sir or Madam,

I am developing [PROJECT NAME — working title "Orbis Gentium"], an interactive web map (a flat world map) that shows
official census and population-register data on ethnicity, nationality, place of birth, language and religion
for countries in Europe and North America. Each region is coloured by its largest category, and clicking on it
shows the full breakdown exactly as published, with the reference year and the source.

From your publications we use the following data, downloaded from your website:

- **Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — population register statistics** (reference year 2026): citizenship, country of birth, ethnicity; shown by municipalities (LAU), country, NUTS 2 regions, NUTS 3 regions.
- **Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — Population and Housing Census 2011** (reference year 2011): language at home; shown by country, NUTS 2 regions.

We could not find a reuse licence on the Official Statistics Portal (the terms page did not load for us). For Madona municipality we join the 2024 LAU polygons of Madona and Varakļāni to match the merged municipality in the 2026 tables; the map marks this boundary as derived.

I would therefore like to ask:

1. Whether we may show these figures (counts and shares by region) on the public map, citing
   Central Statistical Bureau of Latvia (CSP) as the source on every region's detail panel and on the "Sources & methodology" page,
   and keep them in the project's processed data files (the published figures rearranged in a common
   table format, with the same citation).
2. Whether we may include the original files as downloaded from your website in the project's public
   source-code repository, so that the processing can be reproduced. Until we hear from you, we do
   **not** redistribute them: the repository only contains a script that downloads them from your site.
3. Which citation wording you prefer.

The map is [non-commercial / describe the intended use]. It will be available at [PROJECT URL] and the code at
[REPOSITORY URL]. I would be happy to send a preview link or any further details.

Thank you very much for your time.

Kind regards,
[YOUR NAME]
[CONTACT DETAILS]

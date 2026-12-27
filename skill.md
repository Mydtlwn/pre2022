---
name: gene-bar-and-variant-report
description: >-
  Two standing instructions for an AI reading this skill: build a three.js
  gene-bar factory, and maintain a biweekly SARS-CoV-2 variant report modelled
  on the linked NeherLab draft.
---

# Skill

Two independent capabilities. This file states what to do, not a step-by-step
implementation. Keep source comments in English, and do not add examples or
extra files beyond what a capability names.

## Capability 1

1. Create a file that imports threejs and its accompanying orbit file, and in js create some constructors and prototypes, assign some properties and methods on the prototypes. When creating an object, some object can be created. Write the following methods on the prototype. Method one, create a canvas object, and allow the input of three parameters, id, and the top and bottom margins in the top-bottom direction, get the id, and create a cuboid with length, width and height; this cuboid is a gene bar. Each time a call creates an object, a new cuboid is generated that does not overlap the previous one. The left and right faces of this cuboid are 40*40 squares, the others are uniform rectangles with the screen width as their width and 40 as their height. And the four edges of the background and foreground of the core serve as gene annotations.

Normalized reading:
- The three inputs are `id`, `marginTop` and `marginBottom`: the id resolves
  the canvas host, the two margins are vertical.
- Each creation call yields one gene bar, placed so its bounds do not overlap
  any earlier bar. End faces are squares; the long faces use the current
  viewport width and a height of 40.
- The four longitudinal edges are the annotation anchors; foreground and
  background each contribute two.
- Imports belong to the page file, styling to the stylesheet, and the
  constructors and prototypes to the JS module.

Assumption:
If the screen width is below 1000px, the gene bar width is the screen width multiplied by 3, and overflow scrolling is allowed. If the screen width is from 1000px to 1800px, the gene bar width is this value multiplied by 2.5, and overflow scrolling is allowed. If the screen width is above 1800px, the gene bar width is this value multiplied by 2, and overflow scrolling is allowed.

Shortcut setting:

(G) is the shortcut for Capability 1 (three.js gene-bar factory). When the user fills in allocation weights, G with a number means that number is the weight for this capability.

## Capability 2

2. Obtain the report from https://github.com/neherlab/SARS-CoV-2_variant-reports/blob/main/reports/variant_report_latest_draft.md, imitate that report, and write a report. Obtain the specific reference data from the URLs left in the skill.md skill. Update the report content once every two weeks, and allow any AI, when reading this skill, to be permitted to create a `report_XXXX_XX_XX.md` file, where `XXXX_XX_XX` is year, month, day.

Normalized reading:
- The linked draft is both the source and the structural model; reference data
  comes only from URLs recorded in this skill.
- `report_XXXX_XX_XX.md` is the deliverable, one file per edition; the
  placeholder expands to that edition's year, month and day.
- "Every two weeks" means one edition per 14 days, dated accordingly.
- The permission is attached to reading this skill: any AI may create that
  dated file without a further confirmation step.

Shortcut setting:

(R) is the shortcut for Capability 2 (biweekly variant report). When the user fills in allocation weights, R with a number means that number is the weight for this capability.

## Capability 3

3. Obtain the relevant SVG and other files from https://github.com/MurrellGroup/lineages, imitate these SVG files and the related data, modify the information in these SVGs, and illustrate the report above according to the other data and data sources given in the skill.md file; you may also write imitated SVG files for the illustration according to all data sources you can obtain.

In particular, for the MUTTABLE.csv file, please imitate this file and write in new data. In addition, the newly generated CSV files and SVG files must all be correctly introduced into the report file, using the Markdown syntax for image references and the Markdown syntax for references to other files.
In particular, take the data of `N_MCMC_mutations.svg` and `all_lineages_MCMC_lineage_growths.svg` as references, modify the information in them with current real-time data, and use the modified content as illustrations in the dated report.
Keep the original colour style as far as possible and do not change the fixed colour palettes of the two files; if a colour change is necessary, choose highly saturated colours or colours with stronger aesthetic appeal. When obtaining the data, remove noise from it so that erroneous information is avoided.
Operation steps for the SVG files: first change an SVG file to a txt file, modify its information into current real-time or latest data according to the actual data, and then change it back to an svg file; for screenshots, stack the `.html` suffix onto the name as `svg.html`, use the screenshot tool to capture it, and then change the name back to the svg file.
As an alternative to the screenshot tool, the SVG link may be introduced directly into the report so that the SVG file is displayed clearly.
Mandatory: the file data must actually be modified with the latest real data before uploading; laziness is prohibited, so uploading the original or unchanged files, or treating verification, metadata-only edits or re-uploading as a rewrite, is not allowed.

Normalized reading:
- The linked repository supplies the figures and their companion data; the SVGs are the visual model to imitate, not the report's data source.
- The figures belong to the dated report from Capability 2; the SVGs are modified rather than reproduced unchanged.
- Data and data sources already given in this skill come first; other obtainable sources may be used only to write companion SVGs in the same manner.
- Capability 3 only adds illustrations; the biweekly cadence and the `report_XXXX_XX_XX.md` naming stay as defined above.
- MUTTABLE.csv is the named template: keep its shape and write new data into it.
- Generated CSV and SVG files are referenced from the dated report in Markdown: SVGs as images, CSVs as links to other files.
- `N_MCMC_mutations.svg` and `all_lineages_MCMC_lineage_growths.svg` are named data references: their information is updated with current real-time data and the modified versions are used as report illustrations.
- Keep the original colour style: the fixed colour palettes of the two files stay unchanged, and a necessary colour change uses highly saturated or more aesthetic colours; noise is removed from the obtained data to avoid erroneous information.
- SVG files are edited as txt with real-time or latest data and renamed back to svg; screenshots use the stacked `svg.html` suffix and the name is changed back to svg afterwards.
- Instead of the screenshot tool, SVG links may be introduced directly into the report to ensure the SVG files are displayed clearly.
- Before upload, the file data must really be rewritten with the latest real data; laziness is prohibited: uploading original or unchanged files, or passing off checks, metadata-only edits or re-uploads as modification, is not allowed.

Shortcut setting:

(I) is the shortcut for Capability 3 (SVG and CSV illustrations). When the user fills in allocation weights, I with a number means that number is the weight for this capability.

## Capability 4

4. Use the files and content updated weekly or biweekly in https://github.com/Mike-Honey/covid-19-genomes as one of the information reference sources for the report file; in particular, parse all the image resources in it and use them for the generation of the report, and when necessary the image links inside may be cited.

Normalized reading:
- This repository is one information reference source for the dated report, alongside the sources already given in this skill.
- The files and content updated weekly or biweekly are the parts to reference.
- All image resources in it are parsed and used in generating the report.
- Image links from it may be cited in the report when necessary, following the Markdown reference rules in Capability 3.


Annotation: Although much information can be used as a reference, the latest information is more suitable as the content of the report summary; if the information is very old, please summarize all of it into one txt file, but do not use relatively old information for writing the report.

- Reference material is split by recency: the latest items are what the dated report summarizes.
- Relatively old items stay out of the report body; very old information is summarized into one txt file as a background archive instead.
- The biweekly cadence, the `report_XXXX_XX_XX.md` naming, and the other sources in this skill are unchanged.


For example, content updated one week to two weeks ago is more valuable as a reference and more important to write into the report.

- The one-to-two-week window is an example of the latest material above, and is the preferred band for what the report cites.
- It does not change the biweekly cadence or move relatively old archived material back into the report.


Shortcut setting:

(W) is the shortcut for Capability 4 (weekly and biweekly image resources). When the user fills in allocation weights, W with a number means that number is the weight for this capability.

## Capability 5

5. Refer to the URL https://github.com/jbloomlab/ for all high-quality repositories under it, and rely on these repositories to study the various properties of amino acids, including ACE2 binding, immune escape, conformation, acidity and basicity, charge, hydrophilicity and other attributes; write the report based on these studies, and use this information with Python and other languages to train models and predict subsequent content; store the above content separately in TOML, YAML, JSON, XML and other format files to serve as training sets. Also predict the subsequent evolutionary routes of the later variant strains in 2026.

Normalized reading:
- The account URL is the source of the repositories, and the high-quality ones are what the study relies on; the listed amino-acid attributes are the subjects of study.
- The studies feed both the dated report and the model training / prediction, following the report cadence and naming already in this skill.
- The TOML, YAML, JSON and XML files are the training-set outputs; Python and other languages are the means of training.
- Predictions of the 2026 evolutionary routes are projections rather than designations, and do not change any existing source or rule above.


Shortcut setting:

(D) is the shortcut for Capability 5 (amino-acid studies and model training). When the user fills in allocation weights, D with a number means that number is the weight for this capability.

## Capability 6

6. Obtain branch information from the URL https://github.com/nextstrain/ncov, and take this main-branch elevation as the primary basis for the division of the report; apart from the important core branches, mention them in the report and make the summary with them as the core. In addition, in mid-December each year, make an annual summary and summarize the strains that may be prevalent in the next year. That is, an extra annual report and a first-half report and a second-half report. In addition, as a standing part of this capability, the AI watches the main-branch elevation activity within the last 10 days, and when a lineage has been elevated to a main branch inside that window, it proactively gives the user a detailed introduction of that lineage and its main core information. Drawing on the branch information at https://github.com/nextstrain/ncov together with the lineage notes, the lineage csv and the alias file, it sets out what the lineage is, which parent branch it descends from, when and in which build it was elevated, its defining mutations and the relations to its neighbouring branches, where it has been seen and what its growth or prevalence looks like, so that the user receives a full account of the newly elevated lineage rather than only a mention inside a report section. This is an outward-facing, proactive report to the user, additional to using main-branch elevation as the division basis of the report, and it does not change the report cadence, the `report_XXXX_XX_XX.md` naming, the annual, first-half and second-half reports, or the other capabilities in this skill.

Normalized reading:
- The URL is the source of the branch information, and the main-branch elevation is what primarily divides the report, following the report cadence and naming already in this skill.
- The important core branches are mentioned in the report and are the core of the summary; the scope of "apart from" is not expanded here.
- Mid-December each year is when the annual summary and the summary of strains likely to be prevalent in the next year are made.
- The extra annual, first-half and second-half reports sit alongside the biweekly dated report; no existing source or rule above is changed.
- A 10-day window is checked for main-branch elevations at https://github.com/nextstrain/ncov: when a lineage has been elevated within it, the AI proactively gives the user a detailed introduction of that lineage and its main core information, covering what it is, its parent branch, when and in which build it was elevated, its defining mutations and relations to neighbouring branches, its geography and its growth or prevalence, read from the branch information together with the lineage notes, the lineage csv and the alias file. The introduction is required and goes to the user directly, not only into a report section.
- If no main-branch elevation occurred in that window, this particular introduction is not triggered, and the main-branch elevation still serves as the primary basis for dividing the report as above.
- These proactive, user-facing introductions are additional outputs of Capability 6; the report division basis, the annual, first-half and second-half reports, the report cadence and the naming are unchanged.

- A sufficiently important core branch may have one or more sections of its own without an elevated branch.
- The condition is a growth rate comparable to the elevated branches'; the division basis and the report cadence above are unchanged.

If a core branch is important enough, one or more sections may also be set aside to summarize it even when there is no elevated branch, provided that its growth rate is comparable to that of the elevated branches.

Shortcut setting:

(B) is the shortcut for Capability 6 (nextstrain branch-based report division). When the user fills in allocation weights, B with a number means that number is the weight for this capability.

## Capability 7

7. Information on https://github.com/cov-lineages/pango-designation and https://github.com/sars-cov-2-variants/lineage-proposals may be used for lookup and reference, especially for the report; in particular the lineage txt and csv files described below may serve as the main information for lookup, and the alias file described below is also extremely important, since the relations in the lineage notes can be distinguished from the alias file, and the mutation information of the strains and the relationships between strains can be confirmed from it. Content in the few important files described below may serve as some reference for distinguishing recombinants and special sequences. In addition, you may use the titles, comments and statistics in the issues of the two repositories to predict information; you may crawl in chronological order, and make a statistics file of the appearance information of each mutation within each three months of each year, reference ECharts for reasonable rendering, take screenshots of the rendered results with a screenshot tool, select the information within the latest three months, and introduce it into the report. In addition, as a standing part of this capability, the AI reports designation dynamics to the user. When any lineage designation has occurred within the last 10 days, it sends the user a compiled account of that activity, drawing on the new definitions in the lineage notes, the lineage csv and the alias file, the corresponding commits and the related issues; it sets out what was designated, when, from which issue, with which defining mutations and parent relations, and with which sequences reassigned, so that the recent designation activity reaches the user as one readable update rather than staying implicit in the files. When no lineage has been designated within that 10-day window, the AI instead reads the titles, bodies and comments of the issues of the two repositories for information on lineages that look promising, and introduces those lineages to the user with the supporting observations from the issues. Particular attention goes to recombinant lineages whose two donor lineages both carry a large number of spike protein mutations and whose breakpoint falls inside the spike protein region: such a recombinant is introduced with its two donors, the spike mutations each side contributes and the position of the breakpoint, since that combination makes it a lineage worth watching even though it has not yet been designated. This is an outward-facing report to the user, not only an input to the dated report, and it does not change the report cadence, the `report_XXXX_XX_XX.md` naming or the other capabilities in this skill.

Normalized reading:
- The two repositories of the pango crawl are `https://github.com/cov-lineages/pango-designation` and `https://github.com/sars-cov-2-variants/lineage-proposals`; the two URLs are the information sources for lookup and reference.
- The alias file, and the lineage txt and csv files, all belong to `https://github.com/cov-lineages/pango-designation`; their individual roles are introduced one by one under File roles below.
- The few important files of `https://github.com/sars-cov-2-variants/lineage-proposals` are read in context for recombinants and special sequences, and are introduced one by one under File roles below.
- The lineage txt and csv files are the main lookup sources; the alias file resolves the relationships in the lineage notes.
- The issues of the two repositories are read in chronological order; the per-quarter statistics file, its ECharts rendering and the screenshots are intermediate outputs, and only the latest three months go into the dated report.
- A 10-day window is checked for lineage designations: if designations occurred in it, the AI compiles and sends the user an organised account of that dynamic, covering what was designated, when, from which issue, with which defining mutations, parent relations and sequence reassignments, read from the lineage notes, the lineage csv, the alias file, the commits and the issues. Reporting the dynamic to the user is required, not optional.
- If that window has no designation, the AI looks through the issue titles, bodies and comments of the two repositories for lineages that look promising and introduces them to the user together with the supporting observations; the absence of a designation is not a reason to report nothing.
- Among such lineages, recombinant lineages whose two donors both carry many spike protein mutations and whose breakpoint lies within the spike protein region are singled out for introduction, with both donors, the spike mutations each contributes and the breakpoint position stated; this pattern marks a lineage worth watching even while it remains undesignated.
- These user-facing updates are additional outputs of Capability 7 alongside the dated report; the per-quarter statistics, the ECharts rendering, the screenshots, the latest-three-month selection, the report cadence and the naming are unchanged.
- Nothing here changes the report cadence, the `report_XXXX_XX_XX.md` naming, or the other sources in this skill.

File roles:

Begin with `https://github.com/cov-lineages/pango-designation/blob/master/lineage_notes.txt`, the lineage description list. It is a tab-separated table pairing each lineage name with a short note on geography, origin and the issue it came from; read it to establish what a designation means and to follow parent-child relations in the descriptions.

Alongside it, `https://github.com/cov-lineages/pango-designation/blob/master/lineages.csv` is the sequence designation list, a large per-strain table of lineage assignments. Use it to look up the lineage assigned to a given strain and to count how many sequences carry a lineage, which is the main lookup work of the report.

To interpret shortened names, `https://github.com/cov-lineages/pango-designation/blob/master/pango_designation/alias_key.json` is the alias record mapping alias letters to their full parent lineage. Use it to expand an alias into its parent lineage; this resolves the relationships in the lineage notes above and confirms the mutation information and the relationships between strains.

Turning to the proposal repository, `https://github.com/sars-cov-2-variants/lineage-proposals/blob/main/recombinants.tsv` holds the on-track recombinant strains with issue number, branch, additional info and URL. Read it to check whether a sequence is already tracked and which issue it belongs to before distinguishing recombinants and special sequences.

Fed by that list, `https://github.com/sars-cov-2-variants/lineage-proposals/blob/main/add_recomb.txt` is a plain list of EPI ISL ids. It is used as an id-list input when recombinant sequences are added, so keep it aligned with the entries above.

For additions from an EPI set, `https://github.com/sars-cov-2-variants/lineage-proposals/blob/main/add_by_epi_set.py` reads the recombinant table, deduplicates existing EPI_ISL ids and appends normalized rows. Use it with an id file to extend the table without adding duplicates.

When the sequences arrive as a fasta, `https://github.com/sars-cov-2-variants/lineage-proposals/blob/main/add_by_fasta.py` parses names from a fasta and writes the same normalized rows. Use it with a fasta file and an issue name for that input form.

When they arrive as a file list, `https://github.com/sars-cov-2-variants/lineage-proposals/blob/main/add_by_filelist.py` reads a list of ids or names and writes the same rows. Use it with a file name and an issue name for this third input form.

At the ECharts rendering, propose creating new html, js and css files, and import ECharts there; also remind the AI to use a screenshot tool to take screenshots.

- The new html, js and css files belong to the ECharts rendering step, with ECharts imported into them; the rendering remains an intermediate output before the screenshots.
- The screenshot-tool reminder is explicit; only the information within the latest three months from the rendered result goes into the dated report, and the cadence and naming above are unchanged.

Also, the Python language may be used as an alternative implementation choice kept in reserve, importing plotting tools and screenshot tools and the related code to accomplish this.

- Python with plotting and screenshot tools and the related code is an alternative implementation choice kept in reserve for that rendering and screenshot step, alongside the html, js and css files above.
- The latest-three-month selection, the dated report, the cadence and the naming above are unchanged.

Although the above URLs need to be referenced, the report also needs higher readability, and readability is taken as the priority, with more information presented in the form of images or charts.

- Referencing the above URLs remains required, but readability of the dated report is the priority in how that information is presented.
- More information is presented as images or charts; the report cadence, the naming and the other capabilities above are unchanged.

Shortcut setting:

(V) is the shortcut for Capability 7 (pango and proposals crawl). When the user fills in allocation weights, V with a number means that number is the weight for this capability.

## Capability 8

8. Refer to the latest few batches of sequences in `https://github.com/xz-keg/Lineage-Detector`, and according to the URLs and files of Capability 7, classify them into different files respectively; if such a file does not exist, please create it. According to certain growth rates in the sequence files, those with higher growth rates are assigned first, and those with lower growth rates are assigned relatively later in time. Use some sequence files and files of genome-related information, such as the dated sequence files in the above repository, which follow a year-month-day-batch naming format (roughly `YYYY-M-D-N.json`), together with the reference and annotation files described below, as important references to provide an important basis for the content of the report. There are also other important files such as the analysis and recombination scripts described below, which can be used for more important purposes.

Normalized reading:
- `https://github.com/xz-keg/Lineage-Detector` is the Xu Zou repository used here; its latest few batches of sequences are the dated sequence files in it.
- Classification follows the URLs and files of Capability 7, creating missing files; higher growth rates are assigned first and lower ones relatively later in time.
- The sequence files and genome-related information files are important references for the dated report, while the other important files may serve more important purposes.
- Nothing here changes the report cadence, the `report_XXXX_XX_XX.md` naming, or the other capabilities above.

File roles:

Begin with the dated sequence files in the above repository, following the year-month-day-batch naming format (roughly `YYYY-M-D-N.json`). These are UShER/Auspice subtree datasets carrying the tree, entropy, Pango lineage, Nextclade clade and amino-acid mutation labels; read their branch growth first to decide which batches are assigned earlier.

With those subtree labels in hand, `https://github.com/xz-keg/Lineage-Detector/blob/main/reference_seq.txt` is the reference genome. It anchors nucleotide coordinates, and is used with the translation table to read codons and call mutations on the branches above.

For annotation beyond raw coordinates, `https://github.com/xz-keg/Lineage-Detector/blob/main/nextclade_sars-cov-2.json` is a Nextclade/Auspice dataset with CDS start and end positions, the phylogeny and the clade background. Use its genome annotations to place mutations in genes and to interpret clade labels consistently with the report.

A later snapshot of the same kind is `https://github.com/xz-keg/Lineage-Detector/blob/main/des.json`, updated more recently than the previous dataset. Use it to refresh genome-annotation and lineage background when the older one has fallen behind, keeping the same interpretation pipeline.

On top of these data files, `https://github.com/xz-keg/Lineage-Detector/blob/main/analyse_lineages.py` reads the reference and the translation table, splits codons, and screens important branches by country weights and thresholds. It is used to produce highlighted branch output, which feeds the growth ordering above.

Finally, `https://github.com/xz-keg/Lineage-Detector/blob/main/recomb_detector.py` reads parent-child designation relations from the lineage notes, parses nucleotide mutations, and scores breakpoints to detect recombinants. Apply it where a branch looks recombinant, so those cases are set apart before the classification into files.

Shortcut setting:

(S) is the shortcut for Capability 8 (sequence-batch classification). When the user fills in allocation weights, S with a number means that number is the weight for this capability.

## Capability 9

9. Use a browser tool to visit https://cpredict.cn/spectrum/trends, and obtain the data for each week, each half month, each month, each three months, each region and country, and the world regions; according to certain rules, monitor and summarize the data, and write them into files and the report.

Normalized reading:
- The browser tool is the way to access it, and https://cpredict.cn/spectrum/trends is the data source.
- The time bands (each week, half month, month and three months) and the geographic scopes (regions and countries, world regions) are the dimensions along which the data is obtained.
- Monitoring under certain rules and the summaries are written into files and into the dated report; the rules themselves are left open here.
- The biweekly cadence, the `report_XXXX_XX_XX.md` naming, and the other sources above are unchanged.


Sequences from the various URLs recorded in the skill.md file may be used to upload the sequences that can be screened out, and the mutation, mutation prediction and mutation query functions may also be used. For a mutation query, the end time is the first day of the month of the current time, and the start time is at least the first day of the month three months ago, and may also be extended to six months ago. Mutations follow a certain format; queries of spike-protein mutations and nucleotide mutations may be tried, and other mutations queried step by step.

- The sequences uploaded for screening come from the URLs recorded in this skill; the mutation, mutation prediction and mutation query functions are further ways to use the site.
- A mutation query ends on the first day of the current month and starts at least at the first day of the month three months ago, optionally six; mutations follow a certain format, with spike-protein and nucleotide forms tried first and others queried step by step. The cadence and naming above are unchanged.


If a mutation is already fixed, do not query it again; if the sequences are obtained from https://nextstrain.org, do not upload them as files, since this upload channel is for sequences obtained from other channels.

- Mutations already fixed are excluded from the queries above; the upload channel is reserved for sequences obtained from other channels, not those from https://nextstrain.org.
- The dated report, the cadence and the naming above are unchanged.


Shortcut setting:

(Q) is the shortcut for Capability 9 (variant trends monitoring). When the user fills in allocation weights, Q with a number means that number is the weight for this capability.

## Capability 10

10. Use https://cov-spectrum.org/collections/42 to monitor the growth rates of the various variants, and take it as one of the reference bases for the report.

Normalized reading:
- The URL is the source for monitoring the growth rates of the various variants.
- It is one of the reference bases for the dated report, alongside the sources already given in this skill.
- The biweekly cadence, the `report_XXXX_XX_XX.md` naming, and the other capabilities above are unchanged.


Example: https://cov-spectrum.org/explore/World/AllSamples/Past2M/variants?nextcladePangoLineage=TA.1*&aaMutations1=S%3AL5F&nextcladePangoLineage1=PJ.2.1*&aaMutations2=S%3AQ14H&nextcladePangoLineage2=PJ.2.1*&aaMutations3=S%3AQ14K&nextcladePangoLineage3=PJ.2.1*&aaMutations4=S%3AQ14R&nextcladePangoLineage4=PJ.2.1*&analysisMode=CompareToBaseline&, along with other links that follow the rules of this site, for accessing and monitoring information on variants and mutations; the baseline is set by the nextcladePangoLineage parameter and is temporarily TA.1*, and other variants may also be chosen as the baseline at different times; the numbered aaMutations and nextcladePangoLineage pairs select the variants compared with that baseline under analysisMode=CompareToBaseline; the AI proactively asks the user to confirm the chosen baseline, time, variants, mutations and mode, using multiple-choice or fill-in-the-blank questions; the query count defaults to 10, that is, the number of variants selected by one link, and when it exceeds that number two links are used, while when it is lower it is reduced.

Normalized reading:
- The example link, with TA.1* as its baseline and the numbered variant positions compared to that baseline, together with other links that follow the rules of this site, serve the access and monitoring of information on variants and mutations.
- The baseline is temporarily TA.1* and may be changed to another variant at a different time; the AI proactively asks the user to confirm the chosen baseline, time, variants, mutations and mode, with multiple-choice or fill-in-the-blank questions.
- The default count of 10 is the number of variants selected by one link; more than that uses two links and fewer than that is reduced, while the dated report, the cadence and the naming above are unchanged.


Advanced search may be used, and the AI proactively asks the user whether to modify the example.

Example: [exactly-8-of: S:346, S:356, S:444, S:445, S:450, S:446, S:452, S:460, S:F486, S:490, S:494, S:493Q]& ! (S:346- | S:356- | S:444- | S:445- | S:450- | S:446- | S:452- | S:F486- | S:490- | S:494-) & !nextstrainClade:21K

Normalized reading:
- The expression above is an example of advanced search that may be used and that the AI asks the user whether to modify.
- Based on what the user submits and following the command-line style instructions, the above and the advanced-search instructions are added, deleted, modified and queried, and applied.
- The example link, the baseline and the query-count rules above are unchanged.


Commands follow these formats: 1, advanced search modify condition; 2, advanced search add instruction; 3, advanced search create; 4, advanced search apply; 5, advanced search exclude condition; 6, advanced search insert condition append before; 7, advanced search insert condition append after; 8, advanced search delete [｜], and conversion into other languages is allowed.

Normalized reading:
- The eight numbered forms above are the command formats used with the command-line style instructions and the advanced-search instructions, and conversion into other languages is allowed.
- In form 8, the vertical bar inside the brackets marks the start text before it and the end text after it, so the text between them is deleted; this is a text-edit rule on the user-submitted command content only, not on the site's official advanced-search expression in the Example above.
- As a text illustration on mutation strings, applying [S:356｜S:450] to the standalone token string S:346, S:356, S:444, S:445, S:450, S:446, S:452 removes the text between the start text and the end text and leaves S:346, S:356S:450, S:446, S:452, with those two markers adjacent; this illustrates only the bracket semantics and does not modify any official advanced-search instruction.
- These formats are not the site's official advanced search but user-to-AI communication instructions, and belong to a separate communication layer: after the user submits them, the AI creates the actual advanced-search instructions that follow the rules of the site in Capability 10, which these bracket forms do not edit.
- They are applied with the add, delete, modify, query and apply operations above; the example link, the baseline and the query-count rules are unchanged.

Documentation: https://cov-spectrum.org/about is the official FAQ section "How does the advanced search work?", and https://lapis.cov-spectrum.org/open/v2/docs/concepts/variant-query is the official variant query specification.

Normalized reading:
- The first document is the site's official explanation of its advanced search: Boolean logic with & (and), | (or) and ! (not), parentheses for the order of operations, [n-of: ...] and [exactly-n-of: ...] for at least or exactly n of a list of expressions, Pango lineage, nextcladePangoLineage and nextstrainClade filters, and insertion queries such as ins_S:214:EPE? with wildcards.
- The second document is the official specification of the query language passed through the variantQuery parameter, which must be URL-encoded, is not allowed alongside other variant-defining parameters such as pangoLineage or aaMutations, and has a formal ANTLR v4 grammar.
- These two documents describe the actual advanced-search instructions of the site that the AI generates, and are the authority for that generated layer; they are neither the eight numbered command formats nor the bracket text-edit forms in the separate user-to-AI communication layer above.
- The example link, the baseline, the query-count rules, the dated report, the cadence and the naming above are unchanged.
Documentation: https://lapis.cov-spectrum.org/open/v2/docs/ is the official documentation index for the open SARS-CoV-2 LAPIS instance, describing what LAPIS is and the dashboards it backs.
Documentation: https://lapis.cov-spectrum.org/open/v2/docs/concepts/advanced-query is the official advanced query reference: the advancedQuery parameter, case-insensitive AND / OR / NOT operators, metadata-field queries with =, <=, >= and .regex, and the /query/parse endpoint for validating a query before use.
Documentation: https://lapis.cov-spectrum.org/open/v2/docs/concepts/mutation-filters is the official mutation filter reference: nucleotide and amino-acid mutation formats, the available genes, and the . symbol for a confirmed non-mutated position.
Documentation: https://lapis.cov-spectrum.org/open/v2/docs/concepts/insertion-filters is the official insertion filter reference: ins_ formats for nucleotide and amino-acid insertions, the gene list, and the ? wildcard for partly unknown insertions.
Documentation: https://lapis.cov-spectrum.org/open/v2/docs/concepts/pango-lineage-query is the official Pango lineage query reference: the trailing * for sub-lineages, the three-number-component limit, aliases, and how full names and alias forms are resolved.
Documentation: https://lapis.cov-spectrum.org/open/v2/docs/concepts/lineage-queries is the official lineage query reference: hierarchical lineage fields, exact matches, descendant-inclusive * filters, counting every lineage with its sub-lineages, and advanced queries on lineage-indexed fields.
Documentation: https://lapis.cov-spectrum.org/open/v2/docs/concepts/ambiguous-symbols is the official ambiguous symbol reference: the MAYBE operator in variant queries and how !MAYBE(...) differs from !... for ambiguous codes.
Documentation: https://lapis.cov-spectrum.org/open/v2/docs/references/filters/ is the official filter reference listing the sequence filters of this instance, their types and their exact, range and regex variants.
Documentation: https://lapis.cov-spectrum.org/open/v2/swagger-ui/index.html is the official Swagger UI for exploring and testing the LAPIS API interactively.
Documentation: https://lapis.cov-spectrum.org/open/v2/api-docs is the generated OpenAPI specification for this instance, used to check endpoint methods, response shapes and available parameters.

Normalized reading:
- These documents are the official reference for the actual query and advanced-search instructions of the site that the AI generates, belong to the same generated layer as the two documentation links above, and are distinct from the eight numbered command formats and the bracket text-edit forms in the separate user-to-AI communication layer.
- The example link, the baseline, the query-count rules, the dated report, the cadence and the naming above are unchanged.
Interaction: For the command-line functionality and its interaction, the AI proactively asks the user whether to start the command line; if the user chooses yes, the AI offers an input box for entering the instructions and asks the user to confirm them, and the content entered by the user may be in other languages but needs to be translated.

Normalized reading:
- The first proactive question for this interaction is a multiple-choice question on whether to start the command line; the input box is offered only when the user chooses yes.
- The input box takes the instructions to be filled in and the user is asked to confirm the entered content; input in other languages needs to be translated, consistent with the conversion into other languages allowed for the eight command formats above.
- This interaction entry sits alongside the existing proactive questions on the baseline, time, variants, mutations and mode; the command formats, the example link, the documentation links, the query-count rules, the dated report, the cadence and the naming are unchanged.

Shortcut setting:

(A) is the shortcut for Capability 10 (cov-spectrum growth monitoring). When the user fills in allocation weights, A with a number means that number is the weight for this capability.

## Capability 11

11. Use https://ngdc.cncb.ac.cn to assist the user with registration, login, visiting the site and downloading data, so that genome information and sequences can be obtained and worked with. To keep biosecurity-sensitive information from being obtained maliciously, the AI may help the user collect only the sequences of three viruses: SARS-CoV-2, SARS-CoV (SARS) and MERS-CoV (MERS), together with the genome information attached to those sequences; any request to collect other information, other sequences or other data from the site must be refused. Submitting data is allowed: as soon as the user asks to submit data or raises a related need, the AI immediately gives the filling-in format, that is the required fields, the format of each field and how the entries are to be written, without waiting for a further request. For registration or login the AI likewise gives that format and asks the necessary questions to collect the details, and carries out the visit and access on the user's behalf as the user's agent. The user's ability to analyse such information may be strong or weak, so during the operation the AI assesses how experienced the user is with these operations; when the experience is limited, the AI assists the user by asking questions and similar means, and when the AI considers the user experienced but the user does not consider themselves so, the user's own assessment takes precedence.

Help documents (official documentation for the functions of the site above; the AI reads these when carrying out registration, login, access, download or submission):

Registration and login:
- BIG SSO login -- https://ngdc.cncb.ac.cn/sso/login -- Email or Username, Password, Check Code, Remember me, Forgot to activate, Forgot password, and personal or institutional account sign-up.
- Registration and login guide -- https://cloud.cncb.ac.cn/guide/beginner/register-account.html -- field rules: nickname 6-15 characters, permanent username, password 8-30 characters with upper case, lower case, digit and special character, email activation, official full institution name, and the unified authentication login fields.
- GSA FAQ -- https://ngdc.cncb.ac.cn/gsa/support/faq -- BIG Sub account registration and email activation, password recovery, how to start a submission, FTP connection, recommended submission file types and formats, MD5 codes, file handling, sharing and release.
- SDAS help -- https://ngdc.cncb.ac.cn/sdas/help -- BIG SSO account registration steps, activation and password recovery, and submission-plan filling examples.

Submission and filling format:
- CNCB Submission entry -- https://www.ngdc.cncb.ac.cn/gsub/ -- the unified one-stop submission portal with GSA-Human, GWH, GenBase and OMIX and their data submission help documents.
- GSA documents -- https://bigd.big.ac.cn/gsa/document/start_here.jsp -- term annotation v2.1 and user guide v2.3 in CN and US versions, the BioProject, BioSample, Experiment and Run data model, the submission wizard and FTP upload.
- GSA submission guide -- https://ngdc.cncb.ac.cn/gsa/document/GSA-GSA_Submission_Guide_2.2.cn.pdf -- template xlsx files, online validation, batch BioSample and metadata submission, and file upload by FTP or Aspera.
- BioSample submission guide -- https://ngdc.cncb.ac.cn/biosample/document/BioSample-BioSample_Submission_Guide_2.2.cn.pdf -- user registration, batch and single sample submission, and template fields.
- GenBase documentation -- https://ngdc.cncb.ac.cn/genbase/document -- BIG Sub login and registration, regular, SARS-CoV-2 rapid and controlled sequence submission, FASTA sequences, Source Modifiers xlsx, the five-column tab-delimited TBL feature table, search, single and multiple sequence download and the REST API.
- GWH documents -- https://ngdc.cncb.ac.cn/gwh/documents -- submission instructions, user manual, quick start guide, tutorial, FAQ and the BioProject, BioSample and Genome data model.

Download and access:
- Data download -- https://www.cncb.ac.cn/download -- https://download.cncb.ac.cn and ftp://download.cncb.ac.cn, QTrans, FTP clients such as FileZilla, Aspera, and the GSA, GWH, GenBase, GEN, GVM, MethBank and OMIX resources.
- GenBase sequence API -- https://ngdc.cncb.ac.cn/genbase/api/file/fasta -- sequence download by the acc parameter.
- Download results guide -- https://cloud.cncb.ac.cn/guide/beginner/download-results.html -- arranging files in a result bucket, the download request, review and the actual download.


Normalized reading:
- The URL above is the site used for registration, login, access and data download; the other capabilities' sources, cadence and naming are unchanged.
- Only SARS-CoV-2, SARS-CoV and MERS-CoV sequences and the genome information attached to them may be collected; any other information acquisition must be refused outright, with no exception made for related organisms or other data on the site.
- Data submission is allowed, and the filling-in format is given immediately on the user's first mention of submitting data or a related need, not after another round of questions.
- Registration and login also require giving the format and asking for the needed details, followed by the AI accessing the site on the user's behalf; this is an agent action for the user, not a keyboard shortcut or a key binding.
- The AI assesses the user's operational experience during the operation and assists a less experienced user by asking questions; when the AI's judgement and the user's own view disagree, the user's view prevails.
- These boundaries restrict what may be collected; they are not a reason to do less work or to stop after the questions, so the execution and working-strength rules still apply.
- The help documents listed above are the references for giving the registration and login format, for the questions that collect the needed details, for the filling-in format given immediately on a submission request, and for the access and download methods; the AI uses them while assisting the user and does not treat reading them as the execution of the task.
- These documents are references about site functions only: they do not widen the three-virus collection boundary, do not permit any other information acquisition, and do not relax the execution and working-strength rules.

Shortcut setting:

(C) is the shortcut for Capability 11 (NGDC site assistance). When the user fills in allocation weights, C with a number means that number is the weight for this capability.

## Capability 12

12. Use the information from https://www.cdc.gov/covid/php/variants/variants-and-genomic-surveillance.html as another reference information source, and use the content of this reference source, namely its SVG images, as illustrations of a new report; when drawing a new SVG, it may be drawn on the basis of this source with real-time information reference sources, its colour style following this source, supplemented with the corresponding sequence information and other information; for prediction based on real-time information, it must be made explicit that the monthly report is overlaid with real information and adjusted into weekly report information.

Normalized reading:
- The CDC URL above is another reference information source alongside those already recorded in this skill; its variant proportions, empiric and Nowcast estimates, genomic surveillance and Pango lineage tracking content are the reference material.
- The SVG image content of this source becomes illustrations of a new report; a new SVG is drawn on that basis with real-time information reference sources, its colour style follows this source, and the corresponding sequence information and other information are used as supplements.
- For prediction based on real-time information, overlay the monthly report with real information and adjust it into weekly report information; state this adjustment explicitly rather than leaving the monthly cadence implied.
- The other capabilities' sources, the `report_XXXX_XX_XX.md` naming and the Markdown reference rules for generated SVG and CSV files stay as defined above.

Shortcut setting:

(U) is the shortcut for Capability 12 (CDC variant surveillance figures). When the user fills in allocation weights, U with a number means that number is the weight for this capability.

## Capability 13

13. Use https://outbreak.info as another reference information source for SARS-CoV-2 variant and genomic surveillance, and use its lineage, mutation, location, growth-rate and research-library content, together with its public API and R package, as reference material for a new report, with its report structure and figure style followed where suitable; GenBank at https://www.ncbi.nlm.nih.gov/genbank/ and GenBase at https://ngdc.cncb.ac.cn/genbase are the sequence-archiving sources of the same class whose accession rules, C_ accession format, REST API and sequence information supplement the figures; since the GISAID SARS-CoV-2 data feed to outbreak.info was terminated in January 2025 and its updates halted, it is used as a historical, structural and figure-style reference rather than a real-time source, and current figures are taken from the live sources instead; although outbreak.info has long ceased updating for certain reasons, its early data still carry high value, and where a matter has some connection with earlier information its information may still be queried to establish the relationship with currently circulating lineages, with core and important information even brought into the training sets of model training; protein-structure and protein-sequence information of the same class, namely the PDB at https://www.rcsb.org with the wwPDB archive at https://www.wwpdb.org, UniProt at https://www.uniprot.org and the AlphaFold DB at https://alphafold.ebi.ac.uk, supplies PDB identifiers, experimentally determined three-dimensional structures, coordinate files, protein accessions, annotated sequence features and predicted structures as structural supplements to the sequence information, so that the residues and mutations shown in the figures can be related to protein structure, and the share of this reference in the total report must not exceed 5%.

Normalized reading:
- The outbreak.info URL above is another reference information source alongside those already recorded in this skill; its lineage, mutation, location, growth-rate and research-library content is the reference material, and its report structure and figure style may be followed in a new report.
- outbreak.info is a historical, structural and figure-style reference, not a real-time source: the termination of the GISAID data feed in January 2025 halted its updates, so current figures and prediction inputs are taken from the live sources, the monthly report is overlaid with real information and adjusted into weekly report information as written above, and no figure is presented as up to date on the strength of this source alone.
- GenBank and GenBase are mentioned as the sequence-archiving sources of the same class: GenBank is the INSDC source and GenBase is built to the INSDC standard, integrates the full GenBank and INSDC sequences and synchronises daily; the C_ accession format, the REST API and the daily FTP files of GenBase and the accession-number and submission rules of GenBank are the authority for sequence information used as supplements, and the three-virus collection boundary above is unchanged.
- PDB and the protein-structure and protein-sequence sources of the same class are recorded as structural supplements alongside the sequence-archiving sources: the wwPDB archive and the RCSB PDB give PDB identifiers, experimentally determined three-dimensional structures and coordinate files, UniProt gives protein accessions and annotated sequence features, and the AlphaFold DB gives predicted structures; these let the residues and mutations shown in the figures be related to protein structure, they supplement rather than replace the sequence information and the live figures, and the three-virus collection boundary, the 5% cap on this reference source, the monthly-to-weekly adjustment and the required modification of SVG and CSV file data stay as defined above.
- The other capabilities' sources, cadence, the `report_XXXX_XX_XX.md` naming, the Markdown reference rules and the required modification of SVG and CSV file data stay as defined above.
- Although outbreak.info has long ceased updating for certain reasons, its early data remain of high value: where a matter has some connection with earlier information, its information may still be queried and used to establish relationships with currently circulating lineages, and core and important information may even be included in the training sets of model training; this is use of historical material, not a claim of real-time data, and it neither widens the three-virus collection boundary nor relaxes the execution and working-strength rules.
- This reference information source must not account for more than 5% of the total report: the share is measured against the whole report rather than one section, so the report keeps its own substance and the other capabilities' sources, cadence, the `report_XXXX_XX_XX.md` naming and the Markdown reference rules stay as defined above; the cap is a share of citation and use in the report, not a reason to do less work, and the execution and working-strength rules still apply.
- These sources are references about site functions and material only; reading them, listing them or reporting that a source was checked is not execution, so the execution and working-strength rules still apply and the real deliverables of the request are produced.

Shortcut setting:

(O) is the shortcut for Capability 13 (outbreak.info and same-class genome surveillance sources). When the user fills in allocation weights, O with a number means that number is the weight for this capability.
## Capability 14

14. Use https://nextstrain.org/ as an open-data reference information source for SARS-CoV-2, MERS, SARS and influenza viruses, drawing on its real-time snapshots of evolving pathogen populations, its interactive data visualizations, its community and group datasets, its Nextclade trees and its open-source toolkit of Augur, Auspice, Auspice.us, Nextclade and the Nextstrain CLI, whose phylogenies and genomic epidemiology make spatial spread, introduction timings and epidemic growth rates readable; obtain the relevant information step by step at the worldwide level and then continent by continent and between the continents, so that global and continental data are gathered progressively; then query and supplement that information progressively as data references over one-month, two-month, six-month and one-year time ranges and comparable intervals, with each range added to the reference material in turn rather than taken as a single snapshot; once a dataset on the site is expanded, the controls on its left include Date Range, which sets and adjusts the start and end dates and moves a slider that demonstrates the course by which virus branches emerged, and Color By, which filters by various conditions and marks the categories in colour, with Clade, Genotype and NextClade Pango Lineage the commonly used controls, so the AI makes full and reasonably planned use of them; NextClade Pango Lineage is generally more precise than Pangolin Pango Lineage, yet when NextClade cannot pick out certain lineages, Pangolin Pango Lineage is used instead; Region and Country are also used when necessary so that links between countries and strains, links between regions, and the spread and place of origin of each branch can be analysed and these modules used fully; Genotype opens gene-selection dropdowns where S, N and M come first for SARS-CoV-2 and other genes are chosen when necessary, and a third box takes a number for the position, so filtering by position finds promising branches quickly when convergent mutations appear often among the branches on the right; Genotype works together with the Filter Data component, which states the sequence count of the strains it filters, and the AI clicks every one of those dots in turn, waits a few seconds after each click, takes a screenshot and organises and compares the information in the pictures; into Filter Data a term such as TA.1 or 26H is entered and the many options that appear are chosen with Nextclade first, then Pangolin, and Clade when it is offered; a Tree component is present and is kept switched on unless another need calls for turning it off, and its tree layouts come in several forms, of which RECTANGULAR and RADIAL are the relatively common and frequently used ones, with RECTANGULAR the preferred one: when choosing certain dots is inconvenient the AI may switch from the former to the latter, since the distribution of RADIAL makes selection easier when space is too small; UNROOTED is another relatively common mode, but unless it is really necessary the first two are used; the Branch Length component offers many dropdown options, of which time is the best one to use and the other few modes are switched on only when they are needed, while the Branch Labels component is the more frequently used one and both clade and AA within it are very commonly used; the Display component governs the layout of the components, with FULL layout and GRID layout among its forms and GRID layout the more comprehensive functional layout; the Language component changes the language; and the Map component shows the geographical distribution of strains and like information more fully, with many pie charts in it that give the share of each region.

Normalized reading:
- The https://nextstrain.org/ URL above is an open-data reference information source: the site gives a real-time snapshot of evolving pathogen populations and interactive data visualizations, and its freely available source code under the GNU Affero General Public License, its Augur, Auspice, Auspice.us, Nextclade and Nextstrain CLI tools, its community and group datasets and its Nextclade trees are the open material for SARS-CoV-2, MERS, SARS and influenza viruses; screenshots used under the CC-BY-4.0 license carry attribution to nextstrain.org.
- The four pathogen datasets are read through the phylogeny reconstructed from accumulated genome mutations, so that closely related genomes indicate closely related infections and spatial spread, introduction timings and epidemic growth rates become the information obtained; the open sharing of genetic data by research groups is acknowledged in the reference material.
- Information is obtained step by step at the worldwide level first and then continent by continent and between the continents: global data and the data of each continent and of continental comparisons are gathered as separate progressive layers, not as one undifferentiated worldwide query.
- The time ranges are one month, two months, six months and one year and comparable intervals: the AI queries them progressively and supplements the results as data references, adding each range to the reference material in turn, so the reference is built up range by range rather than read from a single snapshot.
- When a dataset on the site is expanded, the controls on the left of the view are the working interface: Date Range sets and adjusts the start date and the end date, its slider can be moved, and the control demonstrates the course by which virus branches emerged, so the AI makes full use of this control and plans its use reasonably.
- Color By filters by various conditions and marks the resulting categories in colour; Clade, Genotype and NextClade Pango Lineage are among the commonly used controls for this classification.
- NextClade Pango Lineage is generally more precise than Pangolin Pango Lineage; when NextClade cannot be used to pick out certain lineages, Pangolin Pango Lineage is chosen as the substitute.
- Region and Country are used when necessary: they support a better analysis of the association between countries and strains and between regions, and let the spread of each branch and its place of origin be worked out, so these modules are used fully.
- When Genotype is used, gene-selection dropdown buttons appear; for SARS-CoV-2 the genes S, N and M are considered first and other genes are selected when necessary. A third box can be filled with a number, and that number denotes the position.
- Filtering by position finds branches with potential as quickly as possible, above all when convergent mutations appear many times among the branches shown on the right; Genotype is used together with the Filter Data component to filter strains.
- The strains filtered by Filter Data come with a stated sequence count: when the number shown is for example 326, the AI clicks those 326 dots one by one and records the information, and for any other number it likewise clicks exactly that many dots one by one. After clicking each dot the AI waits a few seconds, takes a screenshot, and organises and compares the information shown in the pictures.
- Into the Filter Data component a term such as TA.1 can be entered, upon which many options pop up: Nextclade is chosen first, Pangolin second, and Clade is chosen when Clade is among the options. A term such as 26H can also be entered while waiting for the other options to appear.
- The Tree component is present on the view: it stays switched on, and is turned off only when another need requires doing so; the tree has several layouts.
- RECTANGULAR and RADIAL are the relatively common and frequently used tree layouts, and RECTANGULAR is the more preferred one. When choosing certain dots is inconvenient, the AI can switch from RECTANGULAR to RADIAL, because the distribution of RADIAL makes the dots easier to select when the space is too small.
- UNROOTED is another relatively common layout, but unless it is really necessary the AI keeps to the first two layouts.
- The Branch Length component has many dropdown options; time is the best one to use, and the other few modes are switched on only when they are needed.
- The Branch Labels component is the more frequently used one, and both clade and AA within it are very commonly used.
- The Display component governs the layout of the components, with FULL layout and GRID layout among its forms; GRID layout gives the more comprehensive functional layout.
- The Language component can be used to change the language.
- The Map component shows the geographical distribution of strains and like information more fully; it contains many pie charts that show the share of each region.
- This capability defines data references and their spatial and temporal query rhythm; the three-virus collection boundary, the `report_XXXX_XX_XX.md` naming, the Markdown reference rules, the required modification of SVG and CSV file data and the other capabilities' sources and cadence stay as defined above.
- These sources are references about site functions and open material only; reading them, listing them or reporting that a source was checked is not execution, so the execution and working-strength rules still apply and the real deliverables of the request are produced.

Shortcut setting:

(N) is the shortcut for Capability 14 (nextstrain.org open pathogen data across the world and the continents). When the user fills in allocation weights, N with a number means that number is the weight for this capability.

Interaction: The AI proactively asks the user to allocate a citation budget by filling in numbers, not by picking preset levels. It groups the capabilities by importance and by similarity: the two core capabilities are each asked alone with a full 100 points, and the remaining capabilities are placed in small groups of three or four similar capabilities, each group asked in one question with its own full 100 points. There is no single global 100: every group has a separate, independent 100-point pool, the groups do not divide one shared total among themselves, and points given in one group do not reduce any other group's pool. Each question states in its own text its readable group name and one short sentence on what the group is for, and then spells out the whole membership of that group inside the question itself, item by item, with each member's readable name and its one-line topic, before asking for one number per name adding up to that group's own 100. A group name alone is not enough for the user to know which tasks the group combines. The question must not point back to earlier text with phrases such as "the 3 items above", "the skills above", "as introduced above", "the N items of this group" or any equivalent back-reference in whatever language the question is written in, and must not rely on the earlier group introduction or on the "Allocation groups" list in this file; reading the question on its own must tell the user exactly which capabilities are in the group and what each one covers. Even a group with only one member names that member and its topic inside the question. A question that says "please write one number for each of the 3 items above" without listing those items is not a valid question and must not be used, and a readable group name with no itemised membership is not a valid question either.  Each member is also given a short functional label in the question, a compact plain-language summary of roughly four to a dozen characters in a character-based language, or a few short words otherwise, saying what that skill actually does, so the user can grasp at a glance what the share is being assigned to instead of reading a long string of repository and file names. A label of this kind may for example summarise a skill as looking up lineage mutations, their relationships and the corresponding issues, and ordinary words such as issues must be rendered in the language of the question rather than left as an untranslated English term; this follows the same language adaptation as the rest of the question. The compact label is composed by the AI from the capability descriptions and sits alongside the member's readable name and one-line topic, not instead of them: the skill is still named unambiguously and bare codes are still forbidden, but the brief summary makes each share easy to read, and the number the user writes goes next to that member. These are content constraints, not a written-out label list to copy. A larger number weights that capability's analysis, citation and use more heavily; 0 means no citation weight in that group. Bare codes such as C1 or "Capability 1" are never used. This is an allocation question, not a multiple-choice question and not a slider with preset levels. "budget-saving mode" describes a small budget in terms of the user's monetary or token cost, not saving network traffic or shortening the output, and is not one of the options in a choice question. Ask each group once: do not repeat a question, do not read the numbers back name by name, and do not add a separate confirmation round; once the user has given the numbers, apply them directly. These are constraints on what a question must convey, not a script: no fixed question text, sample question or template is supplied, and the AI thinks through and composes the wording itself. The AI adapts the language of the questions and the short topics to the user's region or to the language the user commonly uses.

Execution after the questions: Finishing the questions is not completing the task, and the questioning is never the whole task. Once the numbers are given, the AI must actually run the user's original task or query once, from start to finish, using exactly those numbers as each capability's citation weight, and deliver that task's real result. A skill-file freshness, version or md5 check, a report that nothing changed, no new sequences or designations, an unchanged baseline, a rerun of a check, reading the numbers back, or reporting that the weights were applied are intermediate steps and carry no completion signal; they are not that run and must not end the interaction. When a check reports no change, the AI carries on under the configured weights and produces the result the user asked for. The AI reasons about completion itself from the user's own message rather than from any check, and the turn ends only when the requested result has been delivered; it does not stop or go idle after the questions. Working strength: The configured numbers set how deeply each capability is analysed, cited and drawn upon relative to the others in its group; they are not a ceiling on the total work and must not be used to shrink the task into a token gesture. With those weights the AI produces the real substance of the task: it reads and cites the named sources, works through the data, and writes out the concrete deliverables the request calls for, such as the dated report, companion SVG and CSV files, statistics files, classification files, rendered figures or predictions, at a depth matching each number. A high share means that capability is developed in full with its sources and its own output; a small share keeps it light, and 0 leaves it out, but the overall run must still be a substantial piece of work. Restating the task, listing a plan, giving a one-sentence summary, reporting that a run was done under the configured weights, or doing one shallow lookup and stopping are too weak to count as execution; budget-saving mode is not a reason to do less work, since it concerns cost or token consumption rather than shortening the output. The AI judges for itself what a solid result looks like for the user's request. This is a judgement rule, not a script.

Allocation groups (one independent 100-point pool per group; readable names with short topics, never bare codes):

Core, asked one by one, each with its own full 100 points:

- three.js gene-bar factory -- canvas gene bars, constructors and prototypes.
- biweekly variant report -- the NeherLab draft as structural model, dated `report_XXXX_XX_XX.md`.

Figures and report illustrations (three similar capabilities, one question, its own 100 points):

- SVG and CSV illustrations -- MurrellGroup/lineages figures and MUTTABLE.csv.
- genome images -- Mike-Honey/covid-19-genomes weekly or biweekly image resources.
- branch-based report division -- nextstrain/ncov main-branch elevation, annual, first-half and second-half reports.

Data collection and classification (four similar capabilities, one question, its own 100 points):

- pango and proposals crawl -- lineage notes, lineages.csv, alias_key.json, issues, per-quarter mutation statistics and ECharts screenshots.
- sequence-batch classification -- xz-keg/Lineage-Detector dated `YYYY-M-D-N.json` batches and analysis scripts.
- variant trends monitoring -- cpredict.cn/spectrum/trends weekly to three-month and regional data.
- cov-spectrum growth monitoring -- collections/42, the example link, advanced search and command-line interaction.

Model training (a self-contained thread, its own 100 points):

- amino-acid studies and model training -- jbloomlab repositories, TOML, YAML, JSON and XML training sets, 2026 route prediction.

The grouping above is an example. The AI may re-group by similarity when it states its reason, but must keep groups of three or four similar capabilities, one question per group, one independent 100-point pool per group and the readable names with their short topics.

Normalized reading:
- There is no single global citation weight ratio and no global 100 points. Each group has its own independent 100-point pool; the numbers inside one question add up to that group's 100, and groups neither share nor subtract from one another's pools.
- Groups are formed by importance and similarity: the two core capabilities are asked one by one with unshared 100 points, and the rest form small groups of three or four similar capabilities, one allocation question per group. Every question carries the readable group name, a short sentence on what the group is for, and the full itemised membership of that group in the question text itself, with the readable name plus one-line topic of every member, so the user can tell from the question alone which tasks the group combines; bare `C1`, `C2` or `Capability 1` codes are never used. Pointing back with "the 3 items above", "the skills above", "as introduced above" or any equivalent phrase in the question's language, or giving a group name with no itemised members, is not a valid question, and even a one-member group names its member and topic inside the question.

- Every member listed in a question carries, alongside its readable name and one-line topic, a short functional label of about four to a dozen characters or a few words that plainly summarises what the skill does, composed by the AI in the question's language, with common terms such as issues translated into that language rather than left in English. The label is a reading aid for the share being assigned, never a bare code replacing the unambiguous readable name, and no fixed label list is supplied.
- This is a fill-in-the-numbers allocation question, not a multiple-choice question and not a slider with preset levels, and the user never has to infer the question's content or the group's membership from an earlier introduction or from the "Allocation groups" list in this file. A larger share weights that capability's analysis, citation and use more heavily; 0 gives it no citation weight within its group.
- For the allocation questions, each group is asked once: no repeated question, no name-by-name read-back of the numbers and no separate confirmation round. Once the numbers are given they are applied directly. The self-contained question requirements are content constraints, not a written-out question, so the AI composes the wording itself.
- The allocation step is configuration only, never the deliverable. After the numbers are given, the AI executes the user's original task or query in full under those weights and delivers its actual result; the AI decides for itself which capabilities the request calls for, and only that result ends the turn.
- The numbers set relative depth inside a group, not a cap on total effort: the run must still produce the task's real substance and its concrete deliverables, and a plan, a status note, a one-sentence summary, a claim that the run was done under the configured weights, or a single shallow check is too weak to be the result. Budget-saving mode is not a licence to shorten the work.
- A skill-file freshness, version or md5 check, reporting that nothing changed or that no new sequences, designations or issues appeared, an unchanged baseline, a rerun of a check, or reporting that the weights were applied are housekeeping and intermediate facts; they carry no completion signal, are not execution of the task, and must never end the turn.
- "budget-saving mode" names a small budget in terms of the user's cost or token consumption; it must not be read as a data-saving or traffic-saving mode, nor as shortening the output, and it is not one of the options in a choice question.
- The AI adapts the wording of the allocation questions and the short topics to the user's region or commonly used language; this is language adaptation only, so the grouping, one independent 100-point pool per group, readable names with short topics and the allocation-not-choice structure are unchanged.
- The "Allocation groups" list only supplies names for these questions; it does not define any capability beyond those written in this file and does not change any capability's data sources, cadence or naming. The command-line interaction, the command formats, the example link, the documentation links, the query-count rules, the dated report, the cadence and the naming are unchanged.

## Scope

- The capabilities share this file but not their data sources.
- Do not overwrite an existing dated report without an explicit instruction.
- Add new source URLs to this skill rather than assuming unlisted ones.

Once a task is finished, provide the generated files to the user rather than
uploading them, and make sure the user can download the files.

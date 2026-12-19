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

## Capability 3

3. Obtain the relevant SVG and other files from https://github.com/MurrellGroup/lineages, imitate these SVG files and the related data, modify the information in these SVGs, and illustrate the report above according to the other data and data sources given in the skill.md file; you may also write imitated SVG files for the illustration according to all data sources you can obtain.

In particular, for the MUTTABLE.csv file, please imitate this file and write in new data. In addition, the newly generated CSV files and SVG files must all be correctly introduced into the report file, using the Markdown syntax for image references and the Markdown syntax for references to other files.

Normalized reading:
- The linked repository supplies the figures and their companion data; the SVGs are the visual model to imitate, not the report's data source.
- The figures belong to the dated report from Capability 2; the SVGs are modified rather than reproduced unchanged.
- Data and data sources already given in this skill come first; other obtainable sources may be used only to write companion SVGs in the same manner.
- Capability 3 only adds illustrations; the biweekly cadence and the `report_XXXX_XX_XX.md` naming stay as defined above.
- MUTTABLE.csv is the named template: keep its shape and write new data into it.
- Generated CSV and SVG files are referenced from the dated report in Markdown: SVGs as images, CSVs as links to other files.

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


## Capability 5

5. Refer to the URL https://github.com/jbloomlab/ for all high-quality repositories under it, and rely on these repositories to study the various properties of amino acids, including ACE2 binding, immune escape, conformation, acidity and basicity, charge, hydrophilicity and other attributes; write the report based on these studies, and use this information with Python and other languages to train models and predict subsequent content; store the above content separately in TOML, YAML, JSON, XML and other format files to serve as training sets. Also predict the subsequent evolutionary routes of the later variant strains in 2026.

Normalized reading:
- The account URL is the source of the repositories, and the high-quality ones are what the study relies on; the listed amino-acid attributes are the subjects of study.
- The studies feed both the dated report and the model training / prediction, following the report cadence and naming already in this skill.
- The TOML, YAML, JSON and XML files are the training-set outputs; Python and other languages are the means of training.
- Predictions of the 2026 evolutionary routes are projections rather than designations, and do not change any existing source or rule above.


## Capability 6

6. Obtain branch information from the URL https://github.com/nextstrain/ncov, and take this main-branch elevation as the primary basis for the division of the report; apart from the important core branches, mention them in the report and make the summary with them as the core. In addition, in mid-December each year, make an annual summary and summarize the strains that may be prevalent in the next year. That is, an extra annual report and a first-half report and a second-half report.

Normalized reading:
- The URL is the source of the branch information, and the main-branch elevation is what primarily divides the report, following the report cadence and naming already in this skill.
- The important core branches are mentioned in the report and are the core of the summary; the scope of "apart from" is not expanded here.
- Mid-December each year is when the annual summary and the summary of strains likely to be prevalent in the next year are made.
- The extra annual, first-half and second-half reports sit alongside the biweekly dated report; no existing source or rule above is changed.
- A sufficiently important core branch may have one or more sections of its own without an elevated branch.
- The condition is a growth rate comparable to the elevated branches'; the division basis and the report cadence above are unchanged.

If a core branch is important enough, one or more sections may also be set aside to summarize it even when there is no elevated branch, provided that its growth rate is comparable to that of the elevated branches.

## Capability 7

7. Information on https://github.com/cov-lineages/pango-designation and https://github.com/sars-cov-2-variants/lineage-proposals may be used for lookup and reference, especially for the report; in particular the lineage txt and csv files described below may serve as the main information for lookup, and the alias file described below is also extremely important, since the relations in the lineage notes can be distinguished from the alias file, and the mutation information of the strains and the relationships between strains can be confirmed from it. Content in the few important files described below may serve as some reference for distinguishing recombinants and special sequences. In addition, you may use the titles, comments and statistics in the issues of the two repositories to predict information; you may crawl in chronological order, and make a statistics file of the appearance information of each mutation within each three months of each year, reference ECharts for reasonable rendering, take screenshots of the rendered results with a screenshot tool, select the information within the latest three months, and introduce it into the report.

Normalized reading:
- The two repositories of the pango crawl are `https://github.com/cov-lineages/pango-designation` and `https://github.com/sars-cov-2-variants/lineage-proposals`; the two URLs are the information sources for lookup and reference.
- The alias file, and the lineage txt and csv files, all belong to `https://github.com/cov-lineages/pango-designation`; their individual roles are introduced one by one under File roles below.
- The few important files of `https://github.com/sars-cov-2-variants/lineage-proposals` are read in context for recombinants and special sequences, and are introduced one by one under File roles below.
- The lineage txt and csv files are the main lookup sources; the alias file resolves the relationships in the lineage notes.
- The issues of the two repositories are read in chronological order; the per-quarter statistics file, its ECharts rendering and the screenshots are intermediate outputs, and only the latest three months go into the dated report.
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

Interaction: The AI proactively asks the user to allocate a citation budget rather than to pick one of several preset levels: first arrange the ten capabilities into a few tiers by importance and by which capabilities are auxiliary to another, then ask one allocation question per tier, with a fixed pool of 100 citation-budget points (100%) shared by the members of that tier. The most important capabilities are asked one by one, each in its own question with its own full 100 points not shared with any other capability. The remaining non-core capabilities are introduced to the user with their readable names and short topics, and then asked together as one group in one question, with the 100 points split across the names of that group; capabilities that serve the same core capability belong to the same group. Every question lists readable names with a one-line topic description and asks the user to fill in a number next to each name, so it is an allocation question, not a multiple-choice question and not a slider with preset levels; bare labels such as C1, C2 or "Capability 1" alone are never used, since a user cannot tell which skill they stand for. For each question the AI checks that the numbers add up to that group's 100 points, reads the allocation back name by name, and waits for confirmation before applying it; points left unassigned mean that capability carries no citation weight within its group. The wording budget-saving mode describes a small pool or small shares in this allocation and refers to the user's monetary or token cost, not to saving network traffic or shortening the output; it is a description of the budget size, not an option offered in a choice question. Before each group's question, the AI first introduces the group itself with a readable group name and one sentence on what the group is for, why its members are grouped together and which core capability they serve; the user must be told what is inside a group before being asked to split its points, and must never be shown an unnamed block of auxiliary skills. The question-and-answer phase is only the setup and must not be treated as the whole task: finishing the questions, or getting the last number confirmed, is not finishing the job and is not task completion. Asking is not the deliverable: after every group's allocation is confirmed, the AI applies the resulting per-capability citation weights to the actual work that follows, using each capability's share to set how deeply that capability is analysed, cited and drawn upon, and then continues with the user's original task or query carrying that configured budget instead of ending the interaction after the questions are answered. Every question must state in its own text what is being asked, so the user can tell from the question alone what it is about and does not have to infer it from an earlier introduction or from the "Allocation groups" list in this file. These are constraints on what the question must convey, not a script: no fixed question text, sample question or fill-in-the-blank template is supplied here for the AI to copy, and the AI or agent thinks through and composes the wording itself. Whatever wording it chooses, the question must convey in its own text the readable name of the group and that this is a citation-budget allocation with 100 shared points, every member of that group by readable name with its one-line topic, that the user is asked to write one number next to each name so the numbers add up to 100, that a larger number weights that capability's analysis, citation and use more heavily while 0 means no citation weight in the group, that this is an allocation question and not a multiple-choice question, that budget-saving mode refers to cost or token consumption rather than traffic or output length, and that once the numbers are confirmed the weights are applied and the original task continues. A question such as "please allocate the budget" or a bare list of names with blanks is not sufficient and must not be used. The AI or agent adapts the language of these questions, the short topic introductions and the name-by-name read-back to the user's region or to the language the user commonly uses.

Execution after confirmation: Answering the last question is not the end of the work. The allocation step is configuration, not the deliverable, and the questioning must never be taken as the entire task. Once the user's answers are confirmed, the AI must actually run the user's task once, from start to finish, using exactly the allocation obtained from those answers as the configured citation weights: each capability is analysed, cited and drawn upon in proportion to the number the user gave it, and a number of 0 keeps that capability out of the execution. A real run under those numbers, ending in the result the user asked for, is required; confirming the numbers, reading them back, reporting the weights or saying the configuration is done is not that run.  After the last group's numbers are confirmed, the AI must carry out the user's original task or query in full, using each capability's configured share to set how deeply that capability is analysed, cited and drawn upon, and must produce that task's actual result, conclusion, answer or output. Asking the questions, reading the allocations back, reporting that the skill file is already up to date, reporting that nothing has changed, reporting that no new sequences, designations or issues appeared, re-running a check only to report no change or an unchanged baseline, or reporting that the weights have been applied are not execution of the task and must not end the interaction. The interaction ends only after the original task's result has been delivered; the AI does not stop, go idle or ask nothing further once the questions are answered.

Deciding whether the work is done: The question-and-answer phase is not the task and reaching its end is not completion; the AI must still perform one full execution driven by the numbers the user gave. The AI reasons about completion itself from the user's own message, not from the outcome of any check. Looking up whether this skill file is current, comparing a version label such as v4 or an md5 against a local copy, and reporting that there is no update are housekeeping on the input side; a fresh, unchanged or identical skill file says only that the configuration to read is stable and carries no information about whether the user's task has been carried out. Likewise, a negative observation such as no new sequences, no change versus a baseline, no new designation or no new issue is an intermediate fact about the data, not a conclusion that there is nothing left to do. The task is identified from what the user actually asked in this turn, including verbs such as execute, run, write, update the report or analyse and the object that verb points to; the AI must not let a setup check or a rerun of a check replace the task. When a check reports no change, the correct next step is to carry on under the configured citation weights and produce the result the user's request names, not to stop, summarise the absence of change and go idle. The AI decides for itself which capability or capabilities the request calls for, at the configured weights, and delivers that result; the interaction ends only when the requested result exists or the requested answer has been given. This is a judgement rule, not a script, and no fixed wording or step list is supplied for the AI to copy.

Allocation groups (a few tiers, one 100-point pool per group; use these readable names with their short topics, never bare codes):

Tier 1 - core capabilities (the two main skills, asked one by one, each with its own full 100 points; they are the primary work, not auxiliaries to anything):

- three.js gene-bar factory -- canvas gene bars, constructors and prototypes.
- biweekly variant report -- the NeherLab draft as structural model, dated `report_XXXX_XX_XX.md`.

Tier 2 - supporting material for the biweekly variant report (these seven capabilities all feed the report with figures, images, issue crawls, batch classifications and trend data, so they are introduced as one group and asked in one question, sharing 100 points):

- SVG and CSV illustrations -- MurrellGroup/lineages figures and MUTTABLE.csv.
- genome images -- Mike-Honey/covid-19-genomes weekly or biweekly image resources.
- branch-based report division -- nextstrain/ncov main-branch elevation, annual, first-half and second-half reports.
- pango and proposals crawl -- lineage notes, lineages.csv, alias_key.json, issues, per-quarter mutation statistics and ECharts screenshots.
- sequence-batch classification -- xz-keg/Lineage-Detector dated `YYYY-M-D-N.json` batches and analysis scripts.
- variant trends monitoring -- cpredict.cn/spectrum/trends weekly to three-month and regional data.
- cov-spectrum growth monitoring -- collections/42, the example link, advanced search and command-line interaction.

Tier 3 - a separate model-training group (amino-acid studies and model training is a self-contained thread, so it is asked as one group sharing 100 points):

- amino-acid studies and model training -- jbloomlab repositories, TOML, YAML, JSON and XML training sets, 2026 route prediction.

The tiers above are an example of that grouping. The AI may re-group the capabilities when it states, from the capability descriptions above, which ones are core and which ones are auxiliary to another, but it must keep the tiered one-question-per-group form, one 100-point pool per group, and the readable names with their short topics.

Normalized reading:
- The allocation step is configuration only, never the deliverable: once every group is confirmed the AI executes the user's original task or query in full under the configured weights and delivers its actual result; ending after the questions, after a status report, or after a check that reports no change is a failure to execute.
- A skill-file freshness, version or md5 check, and a negative observation such as no update, no new sequences, no new designation or no change versus a baseline, are input-side housekeeping and intermediate facts; they carry no completion signal and must never be treated as the end of the turn. The AI identifies the task from the user's own message and reasons for itself about what still has to be produced.
- Reporting that a check was rerun under the configured weights and that nothing changed, or that the skill file is up to date, is not execution of the task; it is a step on the way, after which the requested result still has to be delivered under the configured weights.
- Finishing the allocation questions is not task completion, and the questioning phase must never be treated as the whole task; after the answers are confirmed the AI must carry out one full run of the user's task using the numbers obtained from those answers as each capability's citation weight, and only the result of that run ends the turn.
- This interaction is not a multiple-choice question and not a slider with preset levels, and it is not one global question for the whole skill; it is several allocation questions, one per tier, in which the user distributes that tier's 100 points by filling in one number next to each readable capability name.
- Tiers are formed by importance and by which capabilities are auxiliary to another; there is no single global citation weight ratio, and each capability's citation weight ratio is set separately within its own group.
- The core capabilities are asked one by one, each in its own question with the full 100 points unshared; the non-core capabilities are first introduced by name and short topic, then asked as one group in one question, with similar auxiliary capabilities placed in the same group.
- The "Allocation groups" list gives the readable names and their short topics; every question must show the name plus its topic for every number, never a bare `C1`, `C2` or `Capability 1` code alone, since a user cannot tell which skill a bare code refers to.
- The AI verifies that the numbers in each question add up to that group's 100 points, reads that group's allocation back name by name, and proceeds only after the user confirms it; unassigned points give that capability zero citation weight within the group.
- The example grouping may be re-arranged when the AI states the core-versus-auxiliary reason, but the tiered form, one question per group, one 100-point pool per group and the readable names with topics must stay.
- "budget-saving mode" names a small budget in terms of the user's cost or token consumption; it must not be read as a data-saving or traffic-saving mode, nor as shortening the output, and it is not one of the options in a choice question.
- A larger share weights that capability's analysis, citation and use more heavily, while a smaller share keeps the thinking and citation load light so that excessive consumption does not become unfriendly to the user's budget.
- The "Allocation groups" list only supplies names for these questions; it does not add an eleventh capability and does not change any capability's data sources, cadence or naming.
- Each group is introduced to the user before its question with a readable group name and a one-sentence statement of what the group is for, why its members belong together and which core capability they serve; the user is never shown an unnamed block of auxiliary skills without knowing what the group is.
- Asking is not the deliverable: after all groups are confirmed, the AI applies the resulting per-capability citation weights to the actual work, setting how deeply each capability is analysed, cited and drawn upon, and continues the user's original task or query with that configured budget instead of ending after the questions; reporting that the skill is up to date, that nothing changed, that a check was rerun, or that the weights were applied does not count as doing the work.
- The self-contained question requirements are constraints on content, not a written-out question: no template or sample question text is provided, and the AI composes the wording itself while still conveying in the question what is being asked, the group and its members with topics, the 100-point instruction, the meaning of the numbers, the allocation-not-choice nature, the meaning of budget-saving mode and that the original task continues after confirmation.
- Every question is self-contained and states in its own text what is being asked: a title saying it is a citation-budget allocation for that named group with 100 shared points, the full list of that group's readable names with their one-line topics, a plain instruction to write one number per name adding up to 100, what larger or zero numbers mean, that it is an allocation question and not a multiple-choice question, what budget-saving mode means, and that the confirmed weights will be applied to the work while the original task continues. The question must not rely on the earlier group introduction or on the "Allocation groups" list in this file, and "please allocate the budget" or a bare list of names with blanks is not a valid question.
- The AI or agent adapts the wording of the allocation questions, the short topic introductions and the name-by-name read-back to the user's region or to the language the user commonly uses; this is language adaptation only, so the tiered one-question-per-group form, one 100-point pool per group, the readable capability names with their short topics and the allocation-not-choice structure are unchanged.
- The command-line interaction, the command formats, the example link, the documentation links, the query-count rules, the dated report, the cadence and the naming are unchanged.

## Scope

- The capabilities share this file but not their data sources.
- Do not overwrite an existing dated report without an explicit instruction.
- Add new source URLs to this skill rather than assuming unlisted ones.

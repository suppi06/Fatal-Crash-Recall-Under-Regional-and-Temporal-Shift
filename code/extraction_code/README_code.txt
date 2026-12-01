EXTRACTION PIPELINE (PDF -> Excel).  Scripts use /tmp paths; keep that layout or edit the paths.

Inputs : dataset_2022.pdf, dataset_2023.pdf, dataset_2024.pdf (MoRTH "Road Accidents in India")
Setup  : pip install openpyxl pandas opencv-python-headless ; tesseract-ocr and poppler-utils installed.

1. Text pages (2022, 2023):  pdftotext -layout per page -> /tmp/pages2022.json, /tmp/pages2023.json
                              (list of page strings; included in ocr_text.zip)
2. 2024 scanned annexures  :  ocr_all.py / ocr_all2.py (300 dpi, auto-rotate), ocr_b.py (450 dpi second pass),
                              ocr_wide.py (400 dpi, wide landscape tables) -> /tmp/o24, /tmp/o24a, /tmp/o24b
                              (the OCR text I used is included in ocr_text.zip)
3. parse.py / parse2.py    :  row parsers (parse2 tolerates OCR noise)
4. extract.py              :  table -> PDF-page map for each year
5. build_data.py           :  column layouts, row repair, per-column check against printed totals
6. panel.py                :  2019-2024 panel (accidents, killed, injured, NH/SH) + two manual corrections
7. merge.py                :  merges the two 2024 OCR passes by checking sums against printed totals
8. build_xlsx.py + finalize.py : write the Excel workbook (formulas), README, QA and source sheets

MODELLING: train_models.py (in the main folder) reads India_Road_Accidents_State_Data_2022-2024.xlsx
and writes Model_Results.xlsx and the three figures.

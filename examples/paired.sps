* Synthetic data only. Set the working directory to the repository root.
GET DATA /TYPE=TXT /FILE='examples/paired.csv'
 /ENCODING='UTF8' /ARRANGEMENT=DELIMITED /FIRSTCASE=2
 /DELCASE=LINE /DELIMITERS="," /VARIABLES=id F8.0 pre F8.0 post F8.0.
T-TEST PAIRS=post WITH pre (PAIRED).

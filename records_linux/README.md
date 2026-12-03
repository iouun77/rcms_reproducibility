# Cross-platform demonstration record (Linux / ELF)

S25_RansomEXX_Linux.json is a Linux (ELF) ransomware build (RansomEXX) analysed by the authors to exercise RCMS on a non-PE target (reviewer request). It is released with the corpus and the published rules reproduce its judgment (recovery.assessment.class = Infeasible), but it is kept separate from the 24-sample coverage statistics in Section 6.1-6.2 to preserve the design corpus for comparison.

Key finding (static analysis): the file key is produced by mbed TLS CTR-DRBG seeded from the OS CSPRNG via getrandom(2) (getrandom_wrapper) and wrapped with RSA-4096; srand(time())+rand() only builds an identifier string (GeneratePreData), not the key. The schema therefore judges it Infeasible, consistent with the absence of any public recovery path.

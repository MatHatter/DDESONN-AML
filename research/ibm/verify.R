source("R/evaluate.R")
metrics <- read.csv("research/ibm/metrics.csv")
stopifnot(nrow(metrics)==40L,all(table(metrics$method,metrics$recipe,metrics$split)==5L))
for (i in seq_len(nrow(metrics))) {
  row <- metrics[i,]
  root <- "artifacts/ibm"
  file <- sprintf("%s%d-%s-%s.bin",row$recipe,row$seed,row$method,row$split)
  y <- readBin(file.path(root,paste0(row$split,".y")),"integer",1e7,endian="little")
  p <- readBin(file.path(root,file),"double",1e7,endian="little")
  # The published argmax rule breaks 0.5 ties towards the negative class.
  m <- evaluate_binary(y,p,.5+.Machine$double.eps/2)
  stopifnot(isTRUE(all.equal(m,unlist(row[names(m)]),tolerance=1e-8)))
}
message("All 40 validation and test rows independently verified.")

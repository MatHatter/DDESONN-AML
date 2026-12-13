source("R/inputs.R")
test <- read_split("test",863900)
for (j in 1:8) {
  s <- readRDS(sprintf("artifacts/grid/test%d.rds",j))
  stopifnot(all(s$id==test[,"id"]), all(s$day==test[,"d"]))
  writeBin(c(test[,"y"],s$score),sprintf("artifacts/grid/check%d.bin",j),endian="little")
}

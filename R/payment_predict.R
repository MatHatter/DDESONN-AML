source("R/payment_grid.R")
keys <- readLines(file.path(out,"test_keys.txt"))
test <- read_matrix("test.x",863900,length(cols))
predict_one <- function(i) {
  task <- grid[i,]
  saved <- readRDS(paste0(prefix(task),".rds"))
  net <- model_for(task)$ensemble[[1]]
  net$weights <- saved$w
  net$biases <- saved$b
  writeBin(score(net,test,acts),paste0(prefix(task),"-DDESONN-test.bin"),endian="little")
  TRUE
}
ok <- parallel::mclapply(which(grid$key %in% keys),predict_one,mc.cores=3)
stopifnot(all(vapply(ok,isTRUE,logical(1))))

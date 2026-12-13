suppressPackageStartupMessages(library(DDESONN))
source("R/evaluate.R")
stopifnot(as.character(packageVersion("DDESONN")) == readLines("DDESONN.version"))
path <- "data/processed/"
fields <- readLines(paste0(path, "names.txt"))
read_split <- function(tag, n) {
  file <- paste0(path, tag, ".bin")
  p <- length(fields) + 3L
  stopifnot(file.size(file) == n*p*8)
  matrix(readBin(file, "double", n*p, endian="little"), n, p,
         dimnames=list(NULL,c("id","d","y",fields)))
}
threshold_f1 <- function(y, s) {
  i <- order(s, decreasing=TRUE)
  k <- cumsum(rle(s[i])$lengths)
  s[i[k[which.max(2*cumsum(y[i])[k]/(k+sum(y)))]]]
}
score <- function(net, x, acts) {
  unlist(lapply(split(seq_len(nrow(x)), ceiling(seq_len(nrow(x))/50000)), function(i)
    as.numeric(net$predict(x[i,,drop=FALSE], net$weights, net$biases, acts)$prediction)),
    use.names=FALSE)
}

source("R/payment_grid.R")
# Highest achievable validation recall with precision >= 70%.
# Each score tie is indivisible. For equal recall, prefer fewer alerts.
precision_floor <- function(y,p) {
  i <- order(p,decreasing=TRUE)
  k <- cumsum(rle(p[i])$lengths)
  hits <- cumsum(y[i])[k]
  ok <- which(10*hits>=7*k)
  if (!length(ok)) return(NA_real_)
  p[i[k[ok[which.max(hits[ok])]]]]
}
base <- "relationships"
methods <- c("DDESONN","Keras")
predictions <- function(key,method,tag,n) {
  scores <- sapply(42:44,function(seed) {
    file <- if(key==base) file.path("artifacts",base,sprintf("%s-%d-%s.bin",method,seed,tag)) else
      file.path(out,sprintf("%s-%d-%s-%s.bin",key,seed,method,tag))
    stopifnot(file.size(file)==8*n)
    readBin(file,"double",n,endian="little")
  })
  colnames(scores) <- 42:44
  cbind(scores,ensemble=rowMeans(scores))
}

source("R/inputs.R")
base <- "artifacts/keras"
out <- "artifacts/network"
extra <- readLines(file.path(out,"names.txt"))
old <- readLines(file.path(base,"columns.txt"))
read_mat <- function(file,n,p) {
  stopifnot(file.size(file)==8*n*p)
  matrix(readBin(file,"double",n*p,endian="little"),n,p)
}
load_data <- function(tag,n) {
  b <- read_mat(file.path(base,paste0(tag,".x")),n,length(old))
  a <- read_mat(file.path(out,paste0(tag,".extra")),n,length(extra))
  colnames(b) <- old
  colnames(a) <- extra
  y <- read_mat(file.path(base,paste0(tag,".meta")),n,3)[,3]
  list(b=b,a=a,y=y)
}
tr <- load_data("train",48237)
va <- load_data("valid",482773)
center <- colMeans(tr$a)
spread <- apply(tr$a,2,sd)
flags <- c("leiden_same","cycle_close","cycle_recent","dynamic_pass")
center[flags] <- 0
spread[flags] <- 1
stopifnot(all(spread>0))
inputs <- function(z,group) {
  cols <- if(group=="all") extra else extra[startsWith(extra,paste0(group,"_"))]
  cbind(z$b,scale(z$a[,cols],center[cols],spread[cols]))
}
acts <- list(relu,sigmoid)

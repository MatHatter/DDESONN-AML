source("R/replay.R")
folder <- "artifacts/flow"
extra <- readLines(file.path(folder,"names.txt"))
load_flow <- function(tag,n) {
  z <- read_split(tag,n)
  file <- file.path(folder,paste0(tag,".bin"))
  p <- length(extra)
  stopifnot(file.size(file)==8*n*p)
  a <- matrix(readBin(file,"double",n*p,endian="little"),n,p,dimnames=list(NULL,extra))
  stopifnot(identical(a[,"id"],z[,"id"]),!anyDuplicated(a[,"id"]))
  cbind(z,a[,-1])
}

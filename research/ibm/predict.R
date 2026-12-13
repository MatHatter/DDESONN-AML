source("R/inputs.R")
root <- "artifacts/ibm"
tasks <- read.csv(file.path(root,"final.csv"))
for (tag in c("valid","test")) {
  file <- file.path(root,paste0(tag,".x"))
  x <- matrix(readBin(file,"double",file.size(file)/4,size=4,endian="little"),ncol=6)
  for (i in seq_len(nrow(tasks))) {
    task <- tasks[i,]
    stem <- file.path(root,paste0(task$id,"-DDESONN"))
    m <- readRDS(paste0(stem,".rds"))
    net <- ddesonn_model(6L,1L,hidden_sizes=as.integer(task$width))$ensemble[[1]]
    net$weights <- m$w
    net$biases <- m$b
    s <- score(net,x,list(relu,sigmoid))
    writeBin(s,paste0(stem,"-",tag,".bin"),endian="little")
  }
}

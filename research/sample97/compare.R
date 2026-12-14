source("R/payment_metrics.R")
out <- "artifacts/keras140"
cols <- readLines(file.path(out,"columns.txt"))
tag <- commandArgs(TRUE)[1]
key <- "h24-r0.125-e128"
for (seed in 42:44) {
  net <- model_for(data.frame(seed=seed,hidden=24L))$ensemble[[1]]
  a <- as.double(c(net$weights[[1]],net$biases[[1]],net$weights[[2]],net$biases[[2]]))
  stopifnot(identical(a,readBin(file.path(out,sprintf("%s-%d.init",key,seed)),"double",length(a))))
}
file <- file.path(out,"validation.rds")
if(tag=="test") valid <- readRDS(file)
n <- if(tag=="valid") 482773 else 863900
y <- read_matrix(paste0(tag,".meta"),n,3)[,3]
rows <- do.call(rbind,lapply(methods,function(method){
  p <- predictions(key,method,tag,n)[,"ensemble"]
  cutoff <- if(tag=="valid") precision_floor(y,p) else valid$cutoff[valid$method==method]
  data.frame(tag,method,cutoff,t(evaluate_binary(y,p,cutoff)))
}))
print(rows)
if(tag=="valid") saveRDS(rows,file) else
  write.csv(rbind(valid,rows),"research/sample97/keras140.csv",row.names=FALSE)

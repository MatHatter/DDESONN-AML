source("R/flow_inputs.R")
out <- "artifacts/keras"
m <- readRDS("benchmark/enhanced.rds")
stopifnot(length(m$cols)==53)
writeLines(m$cols,file.path(out,"columns.txt"))
export <- function(tag,z) {
  x <- scale(z[,m$cols],m$center,m$spread)
  stopifnot(all(is.finite(x)),!anyDuplicated(z[,"id"]))
  writeBin(as.double(x),file.path(out,paste0(tag,".x")),endian="little")
  writeBin(as.double(z[,c("id","d","y")]),file.path(out,paste0(tag,".meta")),endian="little")
}
train <- load_flow("train",1862302)
set.seed(42)
pos <- which(train[,"y"]==1)
neg <- sample(which(train[,"y"]==0),20*length(pos))
sampled <- train[sample(c(pos,neg)),]
stopifnot(nrow(sampled)==48237,length(pos)==2297)
export("train",sampled)
rm(train)
invisible(gc())
export("valid",load_flow("valid",482773))
export("test",load_flow("test",863900))
for (seed in 42:44) {
  acts <- list(relu,sigmoid)
  set.seed(seed)
  n <- ddesonn_model(53L,1L,hidden_sizes=12L,classification_mode="binary",
                     activation_functions=acts,activation_functions_predict=acts)$ensemble[[1]]
  writeBin(as.double(c(n$weights[[1]],n$biases[[1]],n$weights[[2]],n$biases[[2]])),
           file.path(out,paste0(seed,".init")),endian="little")
}

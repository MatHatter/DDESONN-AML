source("R/network_inputs.R")
selected <- readLines(file.path(out,"selected.txt"))
model_for <- function(g,k) readRDS(file.path(out,sprintf("%s-%d.rds",g,k)))
te <- load_data("test",863900)
for (tag in c("train","valid","test")) {
  z <- switch(tag,train=tr,valid=va,test=te)
  x <- inputs(z,selected)
  writeBin(as.double(x),file.path(out,paste0(tag,".x")),endian="little")
  writeLines(colnames(x),file.path(out,"columns.txt"))
  stopifnot(file.copy(file.path(base,paste0(tag,".meta")),out,overwrite=TRUE))
}
for (k in 42:44) {
  m <- model_for(selected,k)
  stopifnot(identical(m$columns,colnames(x)))
  writeBin(m$init,file.path(out,paste0(k,".init")),endian="little")
}
score_group <- function(g,k) {
  m <- model_for(g,k)
  net <- ddesonn_model(length(m$columns),1L,hidden_sizes=12L)$ensemble[[1]]
  net$weights <- m$w
  net$biases <- m$b
  test <- score(net,inputs(te,g),acts)
  writeBin(test,file.path(out,sprintf("%s-%d-test.bin",g,k)),endian="little")
}
for (k in 42:44) score_group(selected,k)
for (g in setdiff(c("leiden","hop","cycle","dynamic","all"),selected)) score_group(g,42)

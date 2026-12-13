source("R/inputs.R")
out <- "artifacts/payment"
cols <- readLines(file.path(out,"columns.txt"))
read_matrix <- function(file,n,p) {
  path <- file.path(out,file)
  stopifnot(file.size(path)==8*n*p)
  matrix(readBin(path,"double",n*p,endian="little"),n,p)
}
acts <- list(relu,sigmoid)
grid <- expand.grid(seed=42:44,hidden=c(12L,24L),rate=c(.06,.125),epochs=64L)
grid <- rbind(data.frame(seed=42:44,hidden=12L,rate=.06,epochs=128L),grid)
grid$key <- with(grid,sprintf("h%d-r%.3f-e%d",hidden,rate,epochs))
model_for <- function(task) {
  set.seed(task$seed)
  ddesonn_model(length(cols),1L,hidden_sizes=task$hidden,classification_mode="binary",
                 activation_functions=acts,activation_functions_predict=acts)
}
prefix <- function(task) file.path(out,sprintf("%s-%d",task$key,task$seed))

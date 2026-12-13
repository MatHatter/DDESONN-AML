# Refit DDESONN on the exported inputs to verify the comparison.
source("R/inputs.R")
out <- Sys.getenv("MATCH_DIR","artifacts/keras")
width <- length(readLines(file.path(out,"columns.txt")))
read_matrix <- function(file,n,p) {
  z <- readBin(file.path(out,file),"double",n*p,endian="little")
  stopifnot(length(z)==n*p)
  matrix(z,n,p)
}
x <- read_matrix("train.x",48237,width)
colnames(x) <- readLines(file.path(out,"columns.txt"))
y <- read_matrix("train.meta",48237,3)[,3,drop=FALSE]
v <- read_matrix("valid.x",482773,width)
z <- read_matrix("test.x",863900,width)
acts <- list(relu,sigmoid)
fit_seed <- function(seed) {
  set.seed(seed)
  model <- ddesonn_model(width,1L,hidden_sizes=12L,classification_mode="binary",
                          activation_functions=acts,activation_functions_predict=acts)
  if (out!="artifacts/keras") {
    n <- model$ensemble[[1]]
    init <- as.double(c(n$weights[[1]],n$biases[[1]],n$weights[[2]],n$biases[[2]]))
    writeBin(init,file.path(out,paste0(seed,".init")),endian="little")
  }
  fit <- ddesonn_fit(model,x,y,num_epochs=128L,lr=.06,numeric_columns=integer(),
                      batch_normalize_data=FALSE,validation_metrics=FALSE,
                      optimizer="adagrad",best_weights_on_latest_weights_off=FALSE)
  net <- fit$ensemble[[1]]
  if (out!="artifacts/keras")
    saveRDS(list(w=net$weights,b=net$biases,columns=colnames(x)),file.path(out,paste0(seed,".rds")))
  for (tag in c("valid","test")) {
    s <- score(net,if(tag=="valid") v else z,acts)
    writeBin(s,file.path(out,sprintf("DDESONN-%d-%s.bin",seed,tag)),endian="little")
  }
  TRUE
}
stopifnot(all(vapply(parallel::mclapply(42:44,fit_seed,mc.cores=3),isTRUE,logical(1))))

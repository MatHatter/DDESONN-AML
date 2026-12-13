# Refit DDESONN on the exported inputs to verify the comparison.
source("R/inputs.R")
out <- "artifacts/keras"
read_matrix <- function(file,n,p) {
  z <- readBin(file.path(out,file),"double",n*p,endian="little")
  stopifnot(length(z)==n*p)
  matrix(z,n,p)
}
x <- read_matrix("train.x",48237,53)
colnames(x) <- readLines(file.path(out,"columns.txt"))
y <- read_matrix("train.meta",48237,3)[,3,drop=FALSE]
v <- read_matrix("valid.x",482773,53)
z <- read_matrix("test.x",863900,53)
acts <- list(relu,sigmoid)
fit_seed <- function(seed) {
  set.seed(seed)
  model <- ddesonn_model(53L,1L,hidden_sizes=12L,classification_mode="binary",
                          activation_functions=acts,activation_functions_predict=acts)
  fit <- ddesonn_fit(model,x,y,num_epochs=128L,lr=.06,numeric_columns=integer(),
                      batch_normalize_data=FALSE,validation_metrics=FALSE,
                      optimizer="adagrad",best_weights_on_latest_weights_off=FALSE)
  net <- fit$ensemble[[1]]
  for (tag in c("valid","test")) {
    s <- score(net,if(tag=="valid") v else z,acts)
    writeBin(s,file.path(out,sprintf("DDESONN-%d-%s.bin",seed,tag)),endian="little")
  }
  TRUE
}
stopifnot(all(vapply(parallel::mclapply(42:44,fit_seed,mc.cores=3),isTRUE,logical(1))))

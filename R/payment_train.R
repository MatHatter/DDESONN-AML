source("R/payment_grid.R")
x <- read_matrix("train.x",48237,length(cols))
colnames(x) <- cols
y <- read_matrix("train.meta",48237,3)[,3,drop=FALSE]
v <- read_matrix("valid.x",482773,length(cols))
for (i in seq_len(nrow(grid))) {
  task <- grid[i,]
  n <- model_for(task)$ensemble[[1]]
  init <- as.double(c(n$weights[[1]],n$biases[[1]],n$weights[[2]],n$biases[[2]]))
  writeBin(init,paste0(prefix(task),".init"),endian="little")
}
write.csv(grid,file.path(out,"grid.csv"),row.names=FALSE)
fit_one <- function(i) {
  task <- grid[i,]
  model <- model_for(task)
  net <- ddesonn_fit(model,x,y,num_epochs=task$epochs,lr=task$rate,
      numeric_columns=integer(),batch_normalize_data=FALSE,validation_metrics=FALSE,
      optimizer="adagrad",best_weights_on_latest_weights_off=FALSE)$ensemble[[1]]
  saveRDS(list(w=net$weights,b=net$biases,columns=cols),paste0(prefix(task),".rds"))
  writeBin(score(net,v,acts),paste0(prefix(task),"-DDESONN-valid.bin"),endian="little")
  message(prefix(task))
  TRUE
}
ok <- parallel::mclapply(seq_len(nrow(grid)),fit_one,mc.cores=3,mc.preschedule=FALSE)
stopifnot(all(vapply(ok,isTRUE,logical(1))))

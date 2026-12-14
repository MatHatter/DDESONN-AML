source("R/payment_metrics.R")
out <- "artifacts/sample97"
x <- read_matrix("train.x",140117,97)
meta <- read_matrix("train.meta",140117,3)
y <- meta[,3,drop=FALSE]
out <- "artifacts/tune97"
cols <- readLines(file.path(out,"columns.txt"))
colnames(x) <- cols
v <- read_matrix("valid.x",482773,97)
stopifnot(length(cols)==97,sum(y)==2297,all(meta[,2] %in% 3:7),!anyDuplicated(meta[,1]))
out <- "artifacts/tune140"
grid <- expand.grid(seed=42:44,hidden=c(16L,24L),rate=c(.09,.125),epochs=c(64L,128L))
grid$key <- with(grid,sprintf("h%d-r%.3f-e%d",hidden,rate,epochs))
grid <- subset(grid,key!="h24-r0.125-e128")
fit <- function(i) {
  task <- grid[i,]
  path <- prefix(task)
  valid <- paste0(path,"-DDESONN-valid.bin")
  if(file.exists(valid) && file.size(valid)==482773*8 && file.exists(paste0(path,".rds"))) return(TRUE)
  net <- ddesonn_fit(model_for(task),x,y,num_epochs=task$epochs,lr=task$rate,
    numeric_columns=integer(),batch_normalize_data=FALSE,validation_metrics=FALSE,
    optimizer="adagrad",best_weights_on_latest_weights_off=FALSE)$ensemble[[1]]
  saveRDS(list(w=net$weights,b=net$biases,columns=cols),paste0(path,".rds"))
  writeBin(score(net,v,acts),valid)
  message(path)
  TRUE
}
ok <- parallel::mclapply(seq_len(nrow(grid)),fit,mc.cores=4,mc.preschedule=FALSE)
stopifnot(all(vapply(ok,isTRUE,logical(1))))

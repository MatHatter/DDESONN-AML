source("R/payment_metrics.R")
out <- "artifacts/sample97"
ref <- "artifacts/tune97"
cols <- readLines(file.path(ref,"columns.txt"))
key <- "h24-r0.125-e128"
grid <- data.frame(seed=42:44,hidden=24L,rate=.125,epochs=128L,key=key)
x <- read_matrix("train.x",140117,97)
colnames(x) <- cols
y <- read_matrix("train.meta",140117,3)[,3,drop=FALSE]
stopifnot(sum(y)==2297)
fit <- function(i) {
  task <- grid[i,]
  model <- model_for(task)
  net <- ddesonn_fit(model,x,y,num_epochs=task$epochs,lr=task$rate,
      numeric_columns=integer(),batch_normalize_data=FALSE,validation_metrics=FALSE,
      optimizer="adagrad",best_weights_on_latest_weights_off=FALSE)$ensemble[[1]]
  saveRDS(list(w=net$weights,b=net$biases,columns=cols),paste0(prefix(task),".rds"))
  TRUE
}
stopifnot(all(vapply(parallel::mclapply(1:3,fit,mc.cores=3),isTRUE,logical(1))))
results <- list()
cuts <- list()
for (tag in c("valid","test")) {
  n <- if(tag=="valid") 482773 else 863900
  out <- ref
  v <- read_matrix(paste0(tag,".x"),n,97)
  labels <- read_matrix(paste0(tag,".meta"),n,3)[,3]
  out <- "artifacts/sample97"
  for(i in 1:3) {
    task <- grid[i,]
    saved <- readRDS(paste0(prefix(task),".rds"))
    net <- model_for(task)$ensemble[[1]]
    net$weights <- saved$w
    net$biases <- saved$b
    writeBin(score(net,v,acts),paste0(prefix(task),"-DDESONN-",tag,".bin"))
  }
  for(out in c(ref,"artifacts/sample97")) {
    p <- predictions(key,"DDESONN",tag,n)[,"ensemble"]
    if(tag=="valid") cuts[[out]] <- precision_floor(labels,p)
    threshold <- cuts[[out]]
    metrics <- evaluate_binary(labels,p,threshold)
    results[[paste(tag,out)]] <- data.frame(tag,out,threshold,t(metrics))
  }
  print(tail(do.call(rbind,results),2))
  write.csv(do.call(rbind,results),"research/sample97/results.csv",row.names=FALSE)
}

source("R/inputs.R")
train <- read_split("train",1862302)
valid <- read_split("valid",482773)
center <- colMeans(train[,fields])
spread <- apply(train[,fields],2,sd)
# Keep indicators binary so rare categories cannot dominate the first layer.
binary <- grepl("^(fmt_|currency_|interbank|self_transfer|fx|lou_same)",fields)
spread[binary | spread==0] <- 1
center[binary] <- 0
transform_x <- function(data, cols) {
  scale(data[,cols,drop=FALSE], center=center[cols], scale=spread[cols])
}
set.seed(42)
pos <- which(train[,"y"]==1)
neg <- sample(which(train[,"y"]==0), 20*length(pos))
sampled <- train[sample(c(pos,neg)),]
rm(train)
invisible(gc())
out <- "artifacts/grid"
dir.create(out,showWarnings=FALSE)
configs <- expand.grid(degree=c(FALSE,TRUE),louvain=c(FALSE,TRUE),iso=c(FALSE,TRUE))
fit_config <- function(j) {
  conf <- configs[j,]
  cols <- fields[(conf$degree | !startsWith(fields,"deg_")) &
                 (conf$louvain | !startsWith(fields,"lou_")) &
                 (conf$iso | fields!="iso")]
  x <- transform_x(sampled,cols)
  v <- transform_x(valid,cols)
  y <- valid[,"y"]
  acts <- list(relu,sigmoid)
  checkpoint <- file.path(out,paste0(j,".rds"))
  stage <- commandArgs(trailingOnly=TRUE)
  extend <- identical(stage,"extend")
  fast <- identical(stage,"rate")
  lr <- if (fast) .125 else .06
  best <- if (extend || fast) readRDS(checkpoint)$row$average_precision else -Inf
  epochs <- if (fast) 32L else if (extend) c(64L,128L) else c(1L,4L,12L,32L)
  for (ep in epochs) {
    set.seed(42)
    model <- ddesonn_model(ncol(x),1L,hidden_sizes=12L,classification_mode="binary",
                           activation_functions=acts,activation_functions_predict=acts)
    fit <- ddesonn_fit(model,x,matrix(sampled[,"y"]),num_epochs=ep,lr=lr,
                        numeric_columns=integer(),batch_normalize_data=FALSE,
                        validation_metrics=FALSE,optimizer="adagrad",
                        best_weights_on_latest_weights_off=FALSE)
    net <- fit$ensemble[[1]]
    s <- score(net,v,acts)
    threshold <- threshold_f1(y,s)
    m <- evaluate_binary(y,s,threshold)
    cat(j,ep,m["average_precision"],m["f1"],"\n")
    row <- data.frame(config=j,conf,epoch=ep,threshold,t(m),lr=lr)
    write.csv(row,file.path(out,sprintf("v%d-%d-%s.csv",j,ep,lr)),row.names=FALSE)
    if (m["average_precision"]>best) {
      best <- m["average_precision"]
      saveRDS(list(w=net$weights,b=net$biases,cols=cols,row=row,
                   center=center[cols],spread=spread[cols]),file.path(out,paste0(j,".rds")))
    }
  }
  TRUE
}
ok <- parallel::mclapply(1:8,fit_config,mc.cores=3,mc.preschedule=FALSE)
stopifnot(all(vapply(ok,isTRUE,logical(1))))

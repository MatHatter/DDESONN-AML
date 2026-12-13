source("R/flow_inputs.R")
train <- load_flow("train",1862302)
valid <- load_flow("valid",482773)
new <- extra[-1]
means <- colMeans(train[,new])
sds <- apply(train[,new],2,sd)
flags <- c("repeated_amount","reverse_seen","new_ach","new_relationship")
means[flags] <- 0
sds[flags] <- 1
stopifnot(all(sds>0))
center <- c(original$center,means)
spread <- c(original$spread,sds)
set.seed(42)
pos <- which(train[,"y"]==1)
neg <- sample(which(train[,"y"]==0),20*length(pos))
sampled <- train[sample(c(pos,neg)),]
rm(train)
invisible(gc())
fit_one <- function(i) {
  task <- tasks[i,]
  cols <- original$cols
  if (task$flow) cols <- c(cols,new)
  x <- scale(sampled[,cols],center[cols],spread[cols])
  acts <- list(relu,sigmoid)
  set.seed(task$seed)
  model <- ddesonn_model(ncol(x),1L,hidden_sizes=12L,classification_mode="binary",
                          activation_functions=acts,activation_functions_predict=acts)
  fit <- ddesonn_fit(model,x,matrix(sampled[,"y"]),num_epochs=task$epoch,lr=.06,
                      numeric_columns=integer(),batch_normalize_data=FALSE,
                      validation_metrics=FALSE,optimizer="adagrad",
                      best_weights_on_latest_weights_off=FALSE)
  net <- fit$ensemble[[1]]
  m <- list(w=net$weights,b=net$biases,cols=cols,center=center[cols],spread=spread[cols])
  s <- replay(m,valid)
  y <- valid[,"y"]
  threshold <- threshold_f1(y,s)
  m$row <- data.frame(task,threshold,t(evaluate_binary(y,s,threshold)))
  print(m$row[,c("seed","flow","epoch","average_precision","f1")])
  saveRDS(m,file.path(folder,paste0("fit",i,".rds")))
  TRUE
}
tasks <- data.frame(seed=c(42L,43L,44L,43L,44L,42L,42L),
                    flow=c(TRUE,FALSE,FALSE,TRUE,TRUE,TRUE,TRUE),
                    epoch=c(rep(128L,5),32L,64L))
ok <- parallel::mclapply(seq_len(nrow(tasks)),fit_one,mc.cores=3,mc.preschedule=FALSE)
stopifnot(all(vapply(ok,isTRUE,logical(1))))

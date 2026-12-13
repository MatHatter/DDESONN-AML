source("R/network_inputs.R")
fit <- function(group,seed=42L) {
  x <- inputs(tr,group)
  set.seed(seed)
  model <- ddesonn_model(ncol(x),1L,hidden_sizes=12L,classification_mode="binary",
                         activation_functions=acts,activation_functions_predict=acts)
  n <- model$ensemble[[1]]
  init <- as.double(c(n$weights[[1]],n$biases[[1]],n$weights[[2]],n$biases[[2]]))
  net <- ddesonn_fit(model,x,matrix(tr$y),num_epochs=128L,lr=.06,
                       numeric_columns=integer(),batch_normalize_data=FALSE,
                       validation_metrics=FALSE,optimizer="adagrad",
                       best_weights_on_latest_weights_off=FALSE)$ensemble[[1]]
  p <- score(net,inputs(va,group),acts)
  t <- threshold_f1(va$y,p)
  row <- data.frame(group,seed,threshold=t,t(evaluate_binary(va$y,p,t)))
  print(row[,c("group","seed","average_precision","f1")])
  saveRDS(list(row=row,w=net$weights,b=net$biases,init=init,center=center,spread=spread,
               columns=colnames(x)),file.path(out,sprintf("%s-%d.rds",group,seed)))
  writeBin(p,file.path(out,sprintf("%s-%d-valid.bin",group,seed)),endian="little")
  row
}
groups <- c("leiden","hop","cycle","dynamic","all")
rows <- parallel::mclapply(groups,fit,mc.cores=3,mc.preschedule=FALSE)
stopifnot(all(vapply(rows,is.data.frame,logical(1))))
val <- do.call(rbind,rows)
selected <- val$group[which.max(val$average_precision)]
writeLines(selected,file.path(out,"selected.txt"))
write.csv(val,"benchmark/network_validation.csv",row.names=FALSE)
print(selected)
follow <- parallel::mclapply(43:44,function(k) fit(selected,k),mc.cores=2)
stopifnot(all(vapply(follow,is.data.frame,logical(1))))

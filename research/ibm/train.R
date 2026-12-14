source("R/inputs.R")
root <- "artifacts/ibm"
args <- commandArgs(TRUE)
stage <- args[1]
tasks <- read.csv(file.path(root,paste0(stage,".csv")))
data_for <- function(tag) {
  y <- readBin(file.path(root,paste0(tag,".y")),"integer",1e7,endian="little")
  x <- readBin(file.path(root,paste0(tag,".x")),"double",length(y)*6,size=4,endian="little")
  stopifnot(length(x)==length(y)*6)
  list(x=matrix(x,length(y),6),y=y)
}
tr <- data_for("train")
va <- data_for("valid")
acts <- list(relu,sigmoid)
net_for <- function(task) {
  set.seed(task$seed)
  ddesonn_model(6L,1L,hidden_sizes=as.integer(task$width),lambda=0,
    activation_functions=acts,activation_functions_predict=acts)$ensemble[[1]]
}
for (i in seq_len(nrow(tasks))) {
  n <- net_for(tasks[i,])
  w <- c(n$weights[[1]],n$biases[[1]],n$weights[[2]],n$biases[[2]])
  writeBin(as.double(w),file.path(root,paste0(tasks$id[i],".init")),endian="little")
}
# Fixed shuffle per epoch shared across methods. Store each ordering once.
for (epoch in seq_len(max(tasks$epochs))) {
  f <- file.path(root,paste0("order",epoch))
  if (!file.exists(f)) {
    set.seed(8000+epoch)
    writeBin(sample.int(length(tr$y))-1L,f,endian="little")
  }
}
train <- function(i) {
  job <- tasks[i,]
  if (stage=="final" && !startsWith(job$id,"DDESONN")) return(TRUE)
  stem <- file.path(root,paste0(job$id,"-DDESONN"))
  net <- net_for(job)
  state <- list()
  best <- -1
  curve <- list()
  for (epoch in seq_len(job$epochs)) {
    order <- readBin(file.path(root,paste0("order",epoch)),"integer",length(tr$y),endian="little")+1L
    for (start in seq(1L,length(order),8192L)) {
      ids <- order[start:min(start+8191L,length(order))]
      y <- matrix(tr$y[ids])
      weights <- 1+(job$positive-1)*y
      g <- net$learn(tr$x[ids,],y,job$lr,"binary",acts,list(job$drop,NULL),
                     weights/sum(weights),gradient_reduction="sum")
      grads <- c(g$grads_matrix,lapply(g$bias_gradients,t))
      step <- DDESONN:::.optimizer_step(state,grads,"adam",job$lr,.9,.999,1e-8)
      state <- step$params
      net$weights <- Map(`-`,net$weights,step$weights_update[1:2])
      net$biases <- Map(`-`,net$biases,step$weights_update[3:4])
    }
    s <- score(net,va$x,acts)
    stopifnot(all(is.finite(s)))
    tp <- sum(va$y[s>.5])
    f1 <- 2*tp/(sum(s>.5)+sum(va$y))
    curve[[epoch]] <- data.frame(epoch,f1,tp,alerts=sum(s>.5))
    message(stem," ",epoch," ",round(f1,5))
    if (f1>best) {
      best <- f1
      at <- epoch
      saveRDS(list(w=net$weights,b=net$biases),paste0(stem,".rds"))
    }
    if (epoch-at>=4) break
  }
  write.csv(do.call(rbind,curve),paste0(stem,".curve"),row.names=FALSE)
  TRUE
}
ok <- parallel::mclapply(seq_len(nrow(tasks)),train,mc.cores=3,mc.preschedule=FALSE)
stopifnot(all(vapply(ok,isTRUE,logical(1))))

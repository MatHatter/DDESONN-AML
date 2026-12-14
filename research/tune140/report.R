source("R/payment_metrics.R")
out <- "artifacts/tune97"
cols <- readLines(file.path(out,"columns.txt"))
vy <- read_matrix("valid.meta",482773,3)[,3]
stopifnot(sum(vy)==539,length(cols)==97)
control <- "h24-r0.125-e128"
design <- expand.grid(hidden=c(16L,24L),rate=c(.09,.125),epochs=c(64L,128L))
design$key <- with(design,sprintf("h%d-r%.3f-e%d",hidden,rate,epochs))
root <- "artifacts/tune140"
report <- "research/tune140"
results <- list()
for(i in seq_len(nrow(design))) {
  job <- design[i,]
  out <- if(job$key==control) "artifacts/sample97" else root
  p <- predictions(job$key,"DDESONN","valid",length(vy))[,"ensemble"]
  cutoff <- precision_floor(vy,p)
  stopifnot(is.finite(cutoff))
  results[[i]] <- data.frame(job,cutoff,t(evaluate_binary(vy,p,cutoff)))
}
val <- do.call(rbind,results)
stopifnot(all(val$precision>=.70))
val <- val[order(-val$f1,-val$average_precision,val$fp),]
val$selected <- seq_len(nrow(val))==1
write.csv(val,file.path(report,"validation.csv"),row.names=FALSE)
saveRDS(val[1,],file.path(root,"locked.rds"))
print(val[,c("key","precision","recall","f1","average_precision")])
winner <- readRDS(file.path(root,"locked.rds"))
out <- "artifacts/tune97"
ty <- read_matrix("test.meta",863900,3)[,3]
stopifnot(sum(ty)==1611)
if(winner$key!=control) {
  z <- read_matrix("test.x",length(ty),97)
  out <- root
  for(seed in 42:44) {
    task <- data.frame(winner,seed=seed)
    net <- model_for(task)$ensemble[[1]]
    saved <- readRDS(paste0(prefix(task),".rds"))
    stopifnot(identical(saved$columns,cols))
    net$weights <- saved$w
    net$biases <- saved$b
    writeBin(score(net,z,acts),paste0(prefix(task),"-DDESONN-test.bin"))
  }
} else out <- "artifacts/sample97"
p <- predictions(winner$key,"DDESONN","test",length(ty))[,"ensemble"]
test <- data.frame(winner[,c("key","cutoff")],t(evaluate_binary(ty,p,winner$cutoff)))
print(test)
write.csv(test,file.path(report,"test.csv"),row.names=FALSE)

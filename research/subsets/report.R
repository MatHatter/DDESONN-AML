source("R/payment_metrics.R")
key <- "h24-r0.125-e64"
folder <- function(i) {
  if (i==0) "artifacts/payment" else if (i==15) "artifacts/pna4" else file.path("artifacts/subsets",i)
}
groups <- c("A","E","D","R")
label <- function(i) if (!i) "none" else paste(groups[as.logical(intToBits(i)[1:4])],collapse="")
jobs <- expand.grid(mask=0:15,method=methods,stringsAsFactors=FALSE)
jobs$groups <- vapply(jobs$mask,label,"")
load_data <- function(i,split) {
  out <<- folder(jobs$mask[i])
  n <- if (split=="valid") 482773 else 863900
  file <- paste0(split,".meta")
  stopifnot(identical(readBin(file.path(out,file),"raw",24*n),
                      readBin(file.path("artifacts/payment",file),"raw",24*n)))
  y <- read_matrix(file,n,3)[,3]
  stopifnot(sum(y)==if(split=="valid") 539 else 1611)
  list(y=y,s=predictions(key,jobs$method[i],split,n)[,"ensemble"])
}
assess <- function(i,split,cut=NULL) {
  d <- load_data(i,split)
  if (is.null(cut)) cut <- precision_floor(d$y,d$s)
  stopifnot(is.finite(cut))
  data.frame(jobs[i,],split,threshold=cut,t(evaluate_binary(d$y,d$s,cut)))
}
v <- do.call(rbind,lapply(seq_len(nrow(jobs)),assess,split="valid"))
stopifnot(all(v$precision>=.70))
v$selected <- FALSE
for (method in methods) {
  ids <- which(v$method==method)
  z <- v[ids,]
  first <- order(-z$recall,-z$precision,-z$average_precision,z$mask)[1]
  v$selected[ids[first]] <- TRUE
}
write.csv(v,"research/subsets/validation.csv",row.names=FALSE)
tst <- do.call(rbind,lapply(seq_len(nrow(jobs)),function(i) assess(i,"test",v$threshold[i])))
tst$selected <- v$selected
for (i in c(0,15)) {
  path <- if(i==0) "benchmark/payment_test.csv" else "research/pna4/test.csv"
  ref <- read.csv(path)
  ref <- ref[ref$key==key & ref$seed=="ensemble" & ref$rule=="floor70" & ref$window=="full",]
  for (m in methods) {
    a <- tst[tst$mask==i & tst$method==m,]
    b <- ref[ref$method==m,]
    for (field in intersect(names(a),names(b))) {
      stopifnot(isTRUE(all.equal(a[[field]],b[[field]],tolerance=1e-10)))
    }
  }
}
write.csv(tst,"research/subsets/test.csv",row.names=FALSE)
effects <- list()
for (data in list(v,tst)) for (m in methods) for (j in 1:4) {
  a <- data[data$method==m,]
  bit <- 2^(j-1)
  off <- a[bitwAnd(a$mask,bit)==0,]
  on <- a[match(off$mask+bit,a$mask),]
  cols <- c("precision","recall","f1","average_precision")
  effects[[length(effects)+1]] <- data.frame(split=a$split[1],method=m,added=groups[j],
    before=off$groups,after=on$groups,100*(on[cols]-off[cols]))
}
e <- do.call(rbind,effects)
write.csv(e,"research/subsets/pairs.csv",row.names=FALSE)
avg <- aggregate(cbind(precision,recall,f1,average_precision)~split+method+added,e,mean)
avg <- merge(avg,aggregate(cbind(f1_wins=as.integer(f1>0))~split+method+added,e,sum))
write.csv(avg,"research/subsets/effects.csv",row.names=FALSE)
print(tst[tst$selected,c("method","groups","precision","recall","f1")])

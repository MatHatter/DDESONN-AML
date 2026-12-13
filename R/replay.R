source("R/inputs.R")
original <- readRDS("benchmark/original.rds")
expected <- subset(read.csv("benchmark/original.csv"),config==6)
replay <- function(m,z) {
  net <- ddesonn_model(length(m$cols),1L,hidden_sizes=12L)$ensemble[[1]]
  net$weights <- m$w
  net$biases <- m$b
  score(net,scale(z[,m$cols],m$center,m$spread),list(relu,sigmoid))
}
verify <- function(window_name,z) {
  metrics <- evaluate_binary(z[,"y"],replay(original,z),original$row$threshold)
  ref <- expected[expected$window==window_name,names(metrics)]
  stopifnot(isTRUE(all.equal(metrics,unlist(ref),tolerance=1e-12)))
  print(metrics)
}
if (sys.nframe()==0L) {
  verify("validation", read_split("valid",482773))
  verify("full", read_split("test",863900))
}

#   (platform sky130hd: 0.2 cố định; platform asap7: ROUTING_LAYER_ADJUSTMENT;
#    designs/sky130hd/aes: 0.3), làm nhãn congestion không cùng thang.
# Mọi lần chạy dùng cùng giá trị ROUTING_LAYER_ADJUSTMENT truyền từ lệnh make.

set_global_routing_layer_adjustment \
  $::env(MIN_ROUTING_LAYER)-$::env(MAX_ROUTING_LAYER) \
  $::env(ROUTING_LAYER_ADJUSTMENT)

set_routing_layers -clock $::env(MIN_CLK_ROUTING_LAYER)-$::env(MAX_ROUTING_LAYER)
set_routing_layers -signal $::env(MIN_ROUTING_LAYER)-$::env(MAX_ROUTING_LAYER)

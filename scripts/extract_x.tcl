# extract_x.tcl — xuất đặc trưng X từ 3_place.odb (trạng thái sau placement)
# Chạy qua:  make ... run RUN_SCRIPT=extract_x.tcl   (xem run_extract.sh)
# Biến môi trường cần có:
#   DATA_OUT            thư mục ghi kết quả
#   GCELL_X_UM, GCELL_Y_UM  kích thước GCell (µm) đọc từ nhãn Y của cùng lần chạy
#   UNIFORM_FR          đường dẫn fastroute_uniform.tcl

set out $::env(DATA_OUT)
file mkdir $out

read_db $::env(RESULTS_DIR)/3_place.odb
set block [ord::get_db_block]

# Nạp lại đúng thiết lập lớp định tuyến (RUDY dùng lưới và tài nguyên của global router)
source $::env(UNIFORM_FR)

# Placement và Pin: lưới mặc định 10 µm -> đặt bằng kích thước GCell để trùng lưới với Y
foreach hm {Placement Pin} {
  gui::set_heatmap $hm GridX $::env(GCELL_X_UM)
  gui::set_heatmap $hm GridY $::env(GCELL_Y_UM)
  gui::set_heatmap $hm rebuild
  gui::dump_heatmap $hm $out/X_[string tolower $hm].csv
}

# RUDY: tính theo lưới của global router
gui::set_heatmap RUDY rebuild
gui::dump_heatmap RUDY $out/X_rudy.csv

set f [open $out/meta_x.txt w]
puts $f "num_insts_place [llength [$block getInsts]]"
puts $f "num_nets_place  [llength [$block getNets]]"
close $f
puts "extract_x: xong -> $out"

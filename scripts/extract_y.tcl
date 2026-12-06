# extract_y.tcl — xuất nhãn Y (bản đồ congestion theo GCell) từ 5_1_grt.odb
# Chạy qua:  make ... run RUN_SCRIPT=extract_y.tcl   (xem run_extract.sh)
# Biến môi trường cần có: DATA_OUT (thư mục ghi kết quả)

set out $::env(DATA_OUT)
file mkdir $out

read_db $::env(RESULTS_DIR)/5_1_grt.odb
set block [ord::get_db_block]

if { [$block getGCellGrid] == "NULL" } {
  puts "LOI: 5_1_grt.odb khong co luoi GCell (global route chua chay?)"
  exit 1
}

# Heatmap "Routing" doc capacity/usage ma global router luu trong database.
# Type Congestion = usage/capacity x 100 (%).
# Direction All  = max(ty le ngang, ty le doc); Horizontal / Vertical = tung huong.
# O co capacity = 0 KHONG duoc ghi ra file (phai coi la thieu, khong phai 0).
foreach dir {All Horizontal Vertical} {
  gui::set_heatmap Routing Layer All
  gui::set_heatmap Routing Type Congestion
  gui::set_heatmap Routing Direction $dir
  gui::set_heatmap Routing rebuild
  gui::dump_heatmap Routing $out/Y_congestion_[string tolower $dir].csv
}

# Thong tin hinh hoc cho manifest
set dbu  [$block getDbUnitsPerMicron]
set die  [$block getDieArea]
set core [$block getCoreArea]
set f [open $out/meta_y.txt w]
puts $f "dbu_per_micron $dbu"
puts $f "die_um [expr {[$die xMin]/double($dbu)}] [expr {[$die yMin]/double($dbu)}] [expr {[$die xMax]/double($dbu)}] [expr {[$die yMax]/double($dbu)}]"
puts $f "core_um [expr {[$core xMin]/double($dbu)}] [expr {[$core yMin]/double($dbu)}] [expr {[$core xMax]/double($dbu)}] [expr {[$core yMax]/double($dbu)}]"
puts $f "num_insts [llength [$block getInsts]]"
close $f
puts "extract_y: xong -> $out"

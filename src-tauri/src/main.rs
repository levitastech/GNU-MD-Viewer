fn main() {
    if gnu_mdv_lib::entries::preflight() {
        gnu_mdv_lib::run();
    }
}

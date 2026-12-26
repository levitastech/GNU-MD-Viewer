fn main() {
    if let Some(paths) = gnu_mdv_lib::entries::preflight() {
        gnu_mdv_lib::run(paths);
    }
}

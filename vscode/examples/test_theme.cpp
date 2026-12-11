#include <iostream>
#include <vector>
#define MAX_ITEMS 100

// comment
namespace fsx {

template <typename T>
class Box : public Base {
 public:
  explicit Box(T value) : value_(value) {}
  T get() const { return value_; }
  static constexpr int kSize = 42;

 private:
  T value_;
};

}  // namespace fsx

int main(int argc, char** argv) {
  std::vector<int> xs = {1, 2, 3};
  auto b = fsx::Box<double>(3.14);
  for (const auto& x : xs) {
    if (x > 1 && b.get() < 5.0) std::cout << "x = " << x << '\n';
  }
  return 0;
}

#include <iostream>
using namespace std;

int add(int a, int b) {
    return a + b;
}

int subtract(int a, int b) {
    return a - b;
}

int multiply(int a, int b) {
    return a * b;
}

double divide(int a, int b) {
    if (b == 0) {
        cout << "Error: division by zero" << endl;
        return 0;
    }
    return (double)a / b;
}

int maxOfTwo(int a, int b) {
    if (a > b) {
        return a;
    }
    return b;
}

int sumOfArray(int arr[], int size) {
    int sum = 0;
    for (int i = 0; i < size; i++) {
        sum += arr[i];
    }
    return sum;
}

int main() {
    int a = 10, b = 5;
    int arr[] = {1, 2, 3, 4, 5};

    cout << "add(10, 5) = " << add(a, b) << endl;
    cout << "subtract(10, 5) = " << subtract(a, b) << endl;
    cout << "multiply(10, 5) = " << multiply(a, b) << endl;
    cout << "divide(10, 5) = " << divide(a, b) << endl;
    cout << "maxOfTwo(10, 5) = " << maxOfTwo(a, b) << endl;
    cout << "sumOfArray({1,2,3,4,5}) = " << sumOfArray(arr, 5) << endl;

    return 0;
}
